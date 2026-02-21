import { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { AccountPanel } from './components/AccountPanel';
import { FilterBar } from './components/FilterBar';
import { ContentCard } from './components/ContentCard';
import { EmptyState } from './components/EmptyState';
import { ContentItem, Account } from './types';
import { 
  fetchContent, 
  fetchAccounts, 
  disconnectAccount
} from './api';

function App() {
  const [content, setContent] = useState<ContentItem[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Filters
  const [platform, setPlatform] = useState('');
  const [contentType, setContentType] = useState('');
  
  // Load data on mount
  useEffect(() => {
    loadData();
    loadAccounts();
    
    // Check for OAuth callback messages
    const params = new URLSearchParams(window.location.search);
    if (params.get('youtube') === 'connected' || params.get('reddit') === 'connected') {
      loadAccounts();
      // Clear URL params
      window.history.replaceState({}, '', window.location.pathname);
    }
  }, []);
  
  // Reload content when filters change
  useEffect(() => {
    loadData();
  }, [platform, contentType]);
  
  const loadData = async () => {
    try {
      setLoading(true);
      const filters: { platform?: string; content_type?: string } = {};
      if (platform) filters.platform = platform;
      if (contentType) filters.content_type = contentType;
      
      const data = await fetchContent(filters);
      setContent(data);
      setError(null);
    } catch (err) {
      setError('Failed to load content');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };
  
  const loadAccounts = async () => {
    try {
      const data = await fetchAccounts();
      setAccounts(data);
    } catch (err) {
      console.error('Failed to load accounts:', err);
    }
  };
  
  const handleDisconnect = async (platformName: string) => {
    try {
      await disconnectAccount(platformName);
      loadAccounts();
    } catch (err) {
      console.error('Failed to disconnect account:', err);
    }
  };
  
  return (
    <div className="app">
      <Header 
        onRefresh={loadData} 
        loading={loading}
        totalItems={content.length}
      />
      
      <main className="main-content">
        <AccountPanel 
          accounts={accounts} 
          onDisconnect={handleDisconnect}
        />
        
        {content.length > 0 && (
          <FilterBar
            platform={platform}
            contentType={contentType}
            onPlatformChange={setPlatform}
            onContentTypeChange={setContentType}
          />
        )}
        
        {loading && content.length === 0 ? (
          <div className="loading">
            <div className="loading-spinner" />
            <span>Loading documents...</span>
          </div>
        ) : error ? (
          <div className="error-message">{error}</div>
        ) : content.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="content-grid">
            {content.map((item, index) => (
              <ContentCard 
                key={item.external_id} 
                item={item} 
                accounts={accounts}
                index={index}
              />
            ))}
          </div>
        )}
      </main>
      
      <style>{`
        .app {
          min-height: 100vh;
          display: flex;
          flex-direction: column;
        }
        
        .main-content {
          flex: 1;
          max-width: 1600px;
          width: 100%;
          margin: 0 auto;
          padding: 2rem;
        }
        
        .loading {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          padding: 4rem;
          color: var(--text-muted);
          gap: 1rem;
        }
        
        .loading-spinner {
          width: 40px;
          height: 40px;
          border: 2px solid var(--border-subtle);
          border-top-color: var(--accent-gold);
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
        
        .error-message {
          text-align: center;
          padding: 2rem;
          color: var(--accent-red);
          background: rgba(220, 38, 38, 0.1);
          border: 1px solid var(--accent-red-muted);
        }
        
        .content-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
          gap: 1.5rem;
        }
        
        @media (max-width: 768px) {
          .main-content {
            padding: 1rem;
          }
          
          .content-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>
    </div>
  );
}

export default App;
