import { FileText, RefreshCw } from 'lucide-react';

interface HeaderProps {
  onRefresh: () => void;
  loading: boolean;
  totalItems: number;
}

export function Header({ onRefresh, loading, totalItems }: HeaderProps) {
  return (
    <header className="header">
      <div className="header-content">
        <div className="header-title">
          <FileText size={28} strokeWidth={1.5} />
          <div>
            <h1>Epstein Corollary</h1>
            <span className="subtitle">Document Archive & Monitor</span>
          </div>
        </div>
        
        <div className="header-stats">
          <div className="stat">
            <span className="stat-value">{totalItems}</span>
            <span className="stat-label">Documents</span>
          </div>
        </div>
        
        <button 
          onClick={onRefresh} 
          disabled={loading}
          className={loading ? 'animate-pulse' : ''}
        >
          <RefreshCw size={14} className={loading ? 'spinning' : ''} />
          {loading ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      
      <style>{`
        .header {
          background: linear-gradient(180deg, var(--bg-secondary) 0%, var(--bg-primary) 100%);
          border-bottom: 1px solid var(--border-subtle);
          padding: 1.5rem 2rem;
          position: sticky;
          top: 0;
          z-index: 100;
        }
        
        .header-content {
          max-width: 1600px;
          margin: 0 auto;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 2rem;
        }
        
        .header-title {
          display: flex;
          align-items: center;
          gap: 1rem;
          color: var(--accent-gold);
        }
        
        .header-title h1 {
          font-size: 1.5rem;
          color: var(--text-primary);
          margin-bottom: -0.25rem;
        }
        
        .subtitle {
          font-family: var(--font-mono);
          font-size: 0.7rem;
          text-transform: uppercase;
          letter-spacing: 0.15em;
          color: var(--text-muted);
        }
        
        .header-stats {
          display: flex;
          gap: 2rem;
        }
        
        .stat {
          text-align: center;
        }
        
        .stat-value {
          display: block;
          font-size: 1.75rem;
          font-weight: 700;
          color: var(--accent-gold);
          font-family: var(--font-mono);
        }
        
        .stat-label {
          font-family: var(--font-mono);
          font-size: 0.65rem;
          text-transform: uppercase;
          letter-spacing: 0.15em;
          color: var(--text-muted);
        }
        
        .header button {
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }
        
        .spinning {
          animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        
        @media (max-width: 768px) {
          .header-stats {
            display: none;
          }
          
          .header-title h1 {
            font-size: 1.2rem;
          }
        }
      `}</style>
    </header>
  );
}
