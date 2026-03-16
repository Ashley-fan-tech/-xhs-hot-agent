import React, { useState } from 'react';
import axios from 'axios';
import './App.css';

// 笔记类型
interface Note {
  title: string;
  author: string;
  likes: string;
  likes_num: number;
  link: string;
  cover: string;
}

// 搜索结果类型
interface SearchResult {
  success: boolean;
  keyword: string;
  count: number;
  notes: Note[];
}

function App() {
  const [keyword, setKeyword] = useState('');
  const [minLikes, setMinLikes] = useState(1000);
  const [scrollTimes, setScrollTimes] = useState(5);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<Note[]>([]);
  const [error, setError] = useState('');

  // 搜索笔记
  const handleSearch = async () => {
    if (!keyword.trim()) {
      setError('请输入搜索关键词');
      return;
    }

    setLoading(true);
    setError('');
    setResults([]);

    try {
      const response = await axios.post<SearchResult>('http://localhost:8000/search', {
        keyword: keyword.trim(),
        min_likes: minLikes,
        scroll_times: scrollTimes,
      });

      if (response.data.success) {
        setResults(response.data.notes);
        if (response.data.notes.length === 0) {
          setError(`没有找到 ${minLikes} 赞以上的笔记，试试降低点赞数要求`);
        }
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || '搜索失败，请确保后端服务已启动');
    } finally {
      setLoading(false);
    }
  };

  // 按回车搜索
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  return (
    <div className="app">
      {/* 头部 */}
      <header className="header">
        <h1>🍠 小红书热点搜索</h1>
        <p>搜索小红书热门笔记，发现流行趋势</p>
      </header>

      {/* 搜索区域 */}
      <div className="search-container">
        <div className="search-box">
          <input
            type="text"
            placeholder="输入关键词，如：AI、美妆、穿搭..."
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            onKeyPress={handleKeyPress}
            className="search-input"
          />
          <button
            onClick={handleSearch}
            disabled={loading}
            className="search-button"
          >
            {loading ? '搜索中...' : '🔍 搜索'}
          </button>
        </div>

        <div className="filters">
          <label>
            最低点赞数：
            <input
              type="number"
              value={minLikes}
              onChange={(e) => setMinLikes(Number(e.target.value))}
              className="filter-input"
            />
          </label>
          <label>
            翻页次数：
            <input
              type="number"
              value={scrollTimes}
              onChange={(e) => setScrollTimes(Number(e.target.value))}
              min={1}
              max={20}
              className="filter-input"
            />
          </label>
        </div>
      </div>

      {/* 错误提示 */}
      {error && <div className="error">{error}</div>}

      {/* 加载提示 */}
      {loading && (
        <div className="loading">
          <div className="spinner"></div>
          <p>正在搜索小红书，请稍候...</p>
          <p className="loading-hint">（首次搜索可能需要登录小红书）</p>
        </div>
      )}

      {/* 搜索结果 */}
      {results.length > 0 && (
        <div className="results">
          <h2>找到 {results.length} 条热门笔记</h2>
          <div className="notes-grid">
            {results.map((note, index) => (
              <a
                key={index}
                href={note.link}
                target="_blank"
                rel="noopener noreferrer"
                className="note-card"
              >
                {note.cover ? (
                  <img
                    src={note.cover}
                    alt={note.title}
                    className="note-cover"
                    onError={(e) => {
                      (e.target as HTMLImageElement).style.display = 'none';
                    }}
                  />
                ) : (
                  <div className="note-cover no-cover">📝</div>
                )}
                <div className="note-body">
                  <h3 className="note-title">{note.title}</h3>
                  <div className="note-meta">
                    <span className="note-author">👤 {note.author}</span>
                    <span className="note-likes">❤️ {note.likes}</span>
                  </div>
                </div>
              </a>
            ))}
          </div>
        </div>
      )}

      {/* 底部 */}
      <footer className="footer">
        <p>基于 React + FastAPI + LangChain 构建</p>
      </footer>
    </div>
  );
}

export default App;
