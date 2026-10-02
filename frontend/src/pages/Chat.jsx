import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { Send, Sparkles, User, FileCode, Plus, MessageSquare, AlertCircle } from 'lucide-react';
import { api } from '../api';

function Chat({ analysis, hasInvestigation }) {
  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    if (analysis) {
      loadHistory();
    }
  }, [analysis]);

  const loadHistory = async () => {
    try {
      const res = await api.getChatHistory();
      setSessions(res.sessions || []);
    } catch (e) {
      console.error('Failed to load history', e);
    }
  };

  const selectSession = (session) => {
    setCurrentSessionId(session.session_id);
    setMessages(session.messages);
  };

  const startNewChat = () => {
    setCurrentSessionId(null);
    setMessages([]);
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleInput = (e) => {
    setInput(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`;
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSend = async (e) => {
    e?.preventDefault();
    if (!input.trim() || !hasInvestigation || loading) return;

    const userMsg = { role: 'user', content: input };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
    
    setLoading(true);
    setError('');

    try {
      const res = await api.sendChatMessage(userMsg.content, currentSessionId);
      
      const asstMsg = {
        role: 'assistant',
        content: res.data.answer,
        citations: res.data.citations
      };
      
      setMessages(prev => [...prev, asstMsg]);
      
      if (!currentSessionId && res.data.session_id) {
        setCurrentSessionId(res.data.session_id);
        loadHistory(); 
      }
    } catch (err) {
      setError(err.message || 'Failed to send message');
    } finally {
      setLoading(false);
    }
  };

  if (!hasInvestigation) {
    return (
      <div className="empty-state card mt-10 mx-10">
        <MessageSquare className="empty-icon text-primary" />
        <h3 className="text-lg font-bold">Chat Unavailable</h3>
        <p>Please run the AI Investigation first to populate the knowledge base for chat.</p>
      </div>
    );
  }

  return (
    <div className="chat-container">
      {/* Sidebar */}
      <div className="chat-sidebar">
        <div className="chat-sidebar-header">
          <button className="btn btn-primary w-full justify-center" onClick={startNewChat}>
            <Plus size={16} /> New Chat
          </button>
        </div>
        
        <div className="chat-history-list">
          <div className="text-xs font-bold text-slate uppercase tracking-wider mb-2 px-4 mt-2">Recent Chats</div>
          {sessions.map(s => {
            const firstMsg = s.messages.find(m => m.role === 'user');
            const title = firstMsg ? firstMsg.content.substring(0, 35) + (firstMsg.content.length > 35 ? '...' : '') : 'New Chat';
            return (
              <button 
                key={s.session_id}
                className={`chat-history-item ${currentSessionId === s.session_id ? 'active' : ''}`}
                onClick={() => selectSession(s)}
              >
                <div className="truncate">{title}</div>
                <div className="text-[10px] opacity-70 mt-1">
                  {new Date(s.updated_at).toLocaleDateString()}
                </div>
              </button>
            )
          })}
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="chat-main">
        <div className="chat-header">
          <div>
            <h2 className="text-lg font-bold text-ink">Repository Chat</h2>
            <div className="text-xs text-slate font-mono">{analysis?.repository_info?.name}</div>
          </div>
          <div className="badge badge-primary"><Sparkles size={12} /> AI Powered</div>
        </div>

        <div className="chat-messages">
          {messages.length === 0 && (
            <div className="flex-1 flex flex-col items-center justify-center text-center max-w-md mx-auto my-auto opacity-80">
              <div className="w-16 h-16 rounded-2xl bg-primary-bg text-primary flex items-center justify-center mb-6 shadow-sm">
                <Sparkles size={32} />
              </div>
              <h3 className="text-2xl font-bold mb-3 text-ink">How can I help?</h3>
              <p className="text-charcoal">
                Ask me anything about the repository architecture, how specific features work, or where to find certain logic.
              </p>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={`chat-message-row ${msg.role}`}>
              <div className="chat-bubble-wrapper">
                <div className={`chat-avatar ${msg.role}`}>
                  {msg.role === 'user' ? <User size={18} /> : <Sparkles size={18} />}
                </div>
                
                <div className="chat-bubble">
                  {msg.role === 'user' ? (
                    <div className="whitespace-pre-wrap">{msg.content}</div>
                  ) : (
                    <div className="prose prose-sm max-w-none">
                      <ReactMarkdown>{msg.content}</ReactMarkdown>
                      
                      {msg.citations?.length > 0 && (
                        <div className="mt-4 pt-4 border-t border-mist/50">
                          <div className="text-xs font-bold text-slate uppercase mb-2">Sources</div>
                          <div className="flex flex-col gap-1">
                            {msg.citations.map((c, j) => (
                              <div key={j} className="text-xs text-charcoal flex items-start gap-2">
                                <span className="text-primary font-mono mt-0.5">[{j+1}]</span>
                                <span>
                                  {c.type === 'file' ? <FileCode size={12} className="inline mr-1 text-slate" /> : null}
                                  {c.display_text || c.reference}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}

          {loading && (
            <div className="chat-message-row assistant">
              <div className="chat-bubble-wrapper">
                <div className="chat-avatar assistant">
                  <Sparkles size={18} />
                </div>
                <div className="chat-bubble">
                  <div className="chat-typing-indicator">
                    <div className="chat-typing-dot"></div>
                    <div className="chat-typing-dot"></div>
                    <div className="chat-typing-dot"></div>
                  </div>
                </div>
              </div>
            </div>
          )}
          
          {error && (
            <div className="mx-auto w-full max-w-3xl flex justify-center mt-2">
              <div className="alert alert-error inline-flex py-2 px-4 rounded-full shadow-sm">
                <AlertCircle size={16} /> <span className="text-sm font-medium">{error}</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <div className="chat-input-wrapper">
          <form className="chat-input-box" onSubmit={handleSend}>
            <textarea
              ref={textareaRef}
              value={input}
              onChange={handleInput}
              onKeyDown={handleKeyDown}
              placeholder="Message RepoLens..."
              rows={1}
              disabled={loading}
            />
            <button 
              type="submit" 
              disabled={!input.trim() || loading}
              className="chat-send-btn"
            >
              <Send size={16} className="ml-0.5" />
            </button>
          </form>
          <div className="text-center mt-3 text-xs text-slate">
            RepoLens AI can make mistakes. Verify important codebase details.
          </div>
        </div>
      </div>
    </div>
  );
}

export default Chat;
