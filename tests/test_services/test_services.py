"""Tests for service layer: GitHub, ZIP, repository, investigation cache."""
import json
import pytest
import zipfile
import tempfile
from pathlib import Path
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock

from app.services.github_service import GitHubService, InvalidURLError
from app.services.zip_service import ZipService, UnsupportedFormatError, ZipSlipError
from app.services.repository_service import RepositoryService, RepositoryTooLargeError
from app.services.investigation_cache import (
    save_investigation_result, load_investigation_result, _get_cache_key, CACHE_DIR
)
from app.models.repository import SourceType


class TestGitHubService:
    def test_valid_urls(self):
        svc = GitHubService()
        assert svc.validate_url("https://github.com/user/repo") is True
        assert svc.validate_url("https://github.com/user/repo.git") is True
        assert svc.validate_url("https://www.github.com/user/repo") is True

    def test_invalid_urls(self):
        svc = GitHubService()
        assert svc.validate_url("https://gitlab.com/user/repo") is False
        assert svc.validate_url("not-a-url") is False
        assert svc.validate_url("https://github.com/user") is False
        assert svc.validate_url("") is False

    def test_clone_rejects_invalid_url(self, tmp_path):
        svc = GitHubService()
        with pytest.raises(InvalidURLError):
            svc.clone("https://notgithub.com/user/repo", tmp_path)


class TestZipService:
    def _create_zip(self, tmp_path, files_dict):
        """Helper: create a ZIP with given files."""
        zip_path = tmp_path / "test.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            for name, content in files_dict.items():
                zf.writestr(name, content)
        return zip_path

    def test_valid_zip_extraction(self, tmp_path):
        svc = ZipService()
        zip_path = self._create_zip(tmp_path, {
            "project/main.py": "print('hello')",
            "project/README.md": "# Hello"
        })
        extract_dir = tmp_path / "extracted"
        extract_dir.mkdir()
        root = svc.extract(zip_path, extract_dir)
        
        # Should detect single top-level "project" dir
        assert root.name == "project"
        assert (root / "main.py").exists()
        assert (root / "README.md").exists()

    def test_invalid_zip_raises(self, tmp_path):
        svc = ZipService()
        bad_file = tmp_path / "bad.zip"
        bad_file.write_text("not a zip file")
        
        with pytest.raises(UnsupportedFormatError):
            svc.extract(bad_file, tmp_path / "out")

    def test_detect_root_single_dir(self, tmp_path):
        svc = ZipService()
        inner = tmp_path / "single_dir"
        inner.mkdir()
        (inner / "file.txt").write_text("test")
        
        assert svc.detect_root(tmp_path) == inner

    def test_detect_root_multiple_items(self, tmp_path):
        svc = ZipService()
        (tmp_path / "file1.txt").write_text("a")
        (tmp_path / "file2.txt").write_text("b")
        
        assert svc.detect_root(tmp_path) == tmp_path


class TestRepositoryService:
    def test_analyse_produces_complete_result(self, sample_repo, test_settings):
        svc = RepositoryService(test_settings)
        from app.models.repository import RepositoryInfo, RepositorySource
        
        repo_info = RepositoryInfo(
            name="test-project",
            source=RepositorySource(source_type=SourceType.ZIP, local_path=str(sample_repo)),
            root_path=str(sample_repo),
            cloned_at=datetime.now(timezone.utc),
            size_bytes=4096
        )
        
        result = svc.analyse(repo_info)
        
        assert result.tree.total_files > 0
        assert len(result.tech_stack.items) > 0
        assert result.statistics.total_files > 0
        assert result.duration_seconds > 0

    def test_size_limit_enforcement(self, tmp_path, test_settings):
        """Verify that repos exceeding size limit are rejected."""
        test_settings.max_repo_size_mb = 0  # 0 MB limit — any content exceeds it
        svc = RepositoryService(test_settings)

        # Create a file that's > 0 bytes
        (tmp_path / "file.txt").write_text("content")

        # Ingest directly by simulating a local path with ZIP source
        # We test the size check by calling ingest with a prepared directory
        # The size check happens after ingestion, so we need a valid ZIP
        import zipfile
        zip_path = tmp_path / "test.zip"
        with zipfile.ZipFile(zip_path, 'w') as zf:
            zf.writestr("project/file.txt", "some content that takes space")

        extract_dir = tmp_path / "extracted"
        extract_dir.mkdir()

        with pytest.raises(RepositoryTooLargeError):
            svc.ingest(SourceType.ZIP, zip_path, extract_dir)


class TestInvestigationCache:
    def test_save_and_load(self, sample_investigation_result, tmp_path):
        import app.services.investigation_cache as cache_mod
        original_dir = cache_mod.CACHE_DIR
        cache_mod.CACHE_DIR = tmp_path / "cache"
        
        try:
            save_investigation_result("test", "dev", "how?", sample_investigation_result)
            loaded = load_investigation_result("test", "dev", "how?", max_age_hours=1)
            assert loaded is not None
            assert loaded.plan.repository_name == "test-project"
        finally:
            cache_mod.CACHE_DIR = original_dir

    def test_load_nonexistent_returns_none(self, tmp_path):
        import app.services.investigation_cache as cache_mod
        original_dir = cache_mod.CACHE_DIR
        cache_mod.CACHE_DIR = tmp_path / "empty_cache"
        
        try:
            result = load_investigation_result("nonexistent", "dev", "what?")
            assert result is None
        finally:
            cache_mod.CACHE_DIR = original_dir

    def test_cache_key_deterministic(self):
        key1 = _get_cache_key("repo", "dev", "question")
        key2 = _get_cache_key("repo", "dev", "question")
        assert key1 == key2

    def test_cache_key_changes_with_input(self):
        key1 = _get_cache_key("repo1", "dev", "question")
        key2 = _get_cache_key("repo2", "dev", "question")
        assert key1 != key2
