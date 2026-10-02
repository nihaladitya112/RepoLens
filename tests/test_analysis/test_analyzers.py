"""Tests for static analysis modules."""
import pytest
from pathlib import Path

from app.analysis.tree_builder import TreeBuilder
from app.analysis.stack_detector import StackDetector
from app.analysis.entry_detector import EntryDetector
from app.analysis.api_detector import APIDetector
from app.analysis.env_detector import EnvDetector
from app.analysis.dependency_graph import DependencyGraph
from app.analysis.symbol_index import SymbolIndexBuilder
from app.models.analysis_models import TechCategory, SymbolKind


class TestTreeBuilder:
    def test_builds_tree_from_directory(self, sample_repo, test_settings):
        builder = TreeBuilder(test_settings)
        tree = builder.analyse(sample_repo)
        
        assert tree.total_files > 0
        assert tree.total_dirs > 0
        assert tree.root.name == sample_repo.name
        assert tree.root.is_dir is True

    def test_ignores_node_modules(self, sample_repo, test_settings):
        builder = TreeBuilder(test_settings)
        tree = builder.analyse(sample_repo)
        
        # node_modules should be filtered out
        child_names = [c.name for c in tree.root.children]
        assert "node_modules" not in child_names

    def test_counts_files_correctly(self, sample_repo, test_settings):
        builder = TreeBuilder(test_settings)
        tree = builder.analyse(sample_repo)
        
        # We created: README.md, requirements.txt, .env, .gitignore,
        # app/__init__.py, app/main.py, app/utils.py,
        # app/models/__init__.py, app/models/user.py,
        # tests/test_main.py
        # (node_modules/package.json should be excluded)
        assert tree.total_files == 10

    def test_empty_directory(self, tmp_path, test_settings):
        builder = TreeBuilder(test_settings)
        tree = builder.analyse(tmp_path)
        
        assert tree.total_files == 0
        assert tree.total_dirs == 1  # Root dir itself
        assert tree.root.is_dir is True


class TestStackDetector:
    def test_detects_python(self, sample_repo, test_settings):
        detector = StackDetector(test_settings)
        stack = detector.analyse(sample_repo)
        
        lang_names = [item.name for item in stack.languages]
        assert "Python" in lang_names

    def test_detects_flask(self, sample_repo, test_settings):
        detector = StackDetector(test_settings)
        stack = detector.analyse(sample_repo)
        
        framework_names = [item.name for item in stack.frameworks]
        assert "Flask" in framework_names

    def test_detects_testing(self, sample_repo, test_settings):
        detector = StackDetector(test_settings)
        stack = detector.analyse(sample_repo)
        
        # pytest is in requirements.txt
        all_names = [item.name for item in stack.items]
        assert any("pytest" in name.lower() for name in all_names)


class TestEntryDetector:
    def test_detects_main_entry(self, sample_repo, test_settings):
        detector = EntryDetector(test_settings)
        entry_points = detector.analyse(sample_repo)
        
        assert len(entry_points) > 0
        paths = [ep.file_path for ep in entry_points]
        assert any("main.py" in p for p in paths)

    def test_empty_repo_returns_empty(self, tmp_path, test_settings):
        detector = EntryDetector(test_settings)
        entry_points = detector.analyse(tmp_path)
        assert entry_points == []


class TestAPIDetector:
    def test_detects_flask_routes(self, sample_repo, test_settings):
        detector = APIDetector(test_settings)
        endpoints = detector.analyse(sample_repo)
        
        assert len(endpoints) > 0
        methods = [ep.method for ep in endpoints]
        paths = [ep.path for ep in endpoints]
        assert "GET" in methods
        assert "/hello" in paths

    def test_empty_repo_returns_empty(self, tmp_path, test_settings):
        detector = APIDetector(test_settings)
        endpoints = detector.analyse(tmp_path)
        assert endpoints == []


class TestEnvDetector:
    def test_detects_env_vars(self, sample_repo, test_settings):
        detector = EnvDetector(test_settings)
        env_vars = detector.analyse(sample_repo)
        
        var_names = [v.name for v in env_vars]
        assert "DATABASE_URL" in var_names
        assert "SECRET_KEY" in var_names

    def test_empty_repo_returns_empty(self, tmp_path, test_settings):
        detector = EnvDetector(test_settings)
        env_vars = detector.analyse(tmp_path)
        assert env_vars == []


class TestDependencyGraph:
    def test_builds_graph(self, sample_repo, test_settings):
        graph = DependencyGraph(test_settings)
        result = graph.analyse(sample_repo)
        
        assert result.connected_components >= 1
        assert len(result.nodes) > 0

    def test_detects_internal_imports(self, sample_repo, test_settings):
        """Add a file with an internal import so the dependency graph can resolve it."""
        # Add an internal import: app/main.py already exists; create a file that imports from app.utils
        service_file = sample_repo / "app" / "service.py"
        service_file.write_text(
            "from app.utils import get_env\n\n"
            "def run():\n"
            "    return get_env('KEY')\n"
        )
        
        graph = DependencyGraph(test_settings)
        result = graph.analyse(sample_repo)
        
        # Should have at least one internal edge (service.py -> utils.py)
        assert len(result.edges) > 0
        target_files = [e.target_file for e in result.edges]
        assert any("utils" in t for t in target_files)


class TestSymbolIndex:
    def test_indexes_functions(self, sample_repo, test_settings):
        builder = SymbolIndexBuilder(test_settings)
        index = builder.analyse(sample_repo)
        
        func_names = [s.name for s in index.symbols if s.kind == SymbolKind.FUNCTION]
        assert "hello" in func_names
        assert "get_env" in func_names

    def test_indexes_classes(self, sample_repo, test_settings):
        builder = SymbolIndexBuilder(test_settings)
        index = builder.analyse(sample_repo)
        
        class_names = [s.name for s in index.symbols if s.kind == SymbolKind.CLASS]
        assert "User" in class_names

    def test_lookup_works(self, sample_repo, test_settings):
        builder = SymbolIndexBuilder(test_settings)
        index = builder.analyse(sample_repo)
        
        results = index.lookup("hello")
        assert len(results) >= 1
        assert results[0].name == "hello"

    def test_lookup_nonexistent_returns_empty(self, sample_repo, test_settings):
        builder = SymbolIndexBuilder(test_settings)
        index = builder.analyse(sample_repo)
        
        results = index.lookup("nonexistent_symbol_xyz")
        assert results == []
