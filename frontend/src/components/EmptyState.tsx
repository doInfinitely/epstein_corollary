import { FileSearch, Terminal } from 'lucide-react';

export function EmptyState() {
  return (
    <div className="empty-state">
      <div className="empty-icon">
        <FileSearch size={48} strokeWidth={1} />
      </div>
      <h2>No Documents Found</h2>
      <p>Run the crawler to populate the database with Epstein-related content.</p>
      
      <div className="instructions">
        <h4><Terminal size={16} /> Run the Crawler</h4>
        <div className="code-block">
          <code>cd crawler && python crawler.py</code>
        </div>
        
        <div className="options">
          <div className="option">
            <code>--resume</code>
            <span>Resume an interrupted crawl</span>
          </div>
          <div className="option">
            <code>--platform youtube</code>
            <span>Crawl only YouTube</span>
          </div>
          <div className="option">
            <code>--platform reddit</code>
            <span>Crawl only Reddit</span>
          </div>
          <div className="option">
            <code>--reset</code>
            <span>Clear progress and start fresh</span>
          </div>
        </div>
        
        <h4 style={{ marginTop: '1.5rem' }}>Required API Keys</h4>
        <ul>
          <li><code>OPENAI_API_KEY</code> - For LLM-based relevance detection</li>
          <li><code>YOUTUBE_API_KEY</code> - For searching YouTube</li>
        </ul>
      </div>
      
      <style>{`
        .empty-state {
          text-align: center;
          padding: 4rem 2rem;
          max-width: 550px;
          margin: 0 auto;
        }
        
        .empty-icon {
          color: var(--accent-gold-dim);
          margin-bottom: 1.5rem;
        }
        
        .empty-state h2 {
          font-size: 1.5rem;
          margin-bottom: 0.5rem;
        }
        
        .empty-state > p {
          color: var(--text-secondary);
          margin-bottom: 2rem;
        }
        
        .instructions {
          text-align: left;
          padding: 1.5rem;
          background: var(--bg-card);
          border: 1px solid var(--border-subtle);
        }
        
        .instructions h4 {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          font-size: 0.85rem;
          margin-bottom: 1rem;
          color: var(--text-secondary);
        }
        
        .code-block {
          padding: 1rem;
          background: var(--bg-primary);
          border: 1px solid var(--border-subtle);
          margin-bottom: 1.25rem;
        }
        
        .code-block code {
          font-family: var(--font-mono);
          font-size: 0.9rem;
          color: var(--accent-gold);
        }
        
        .options {
          display: flex;
          flex-direction: column;
          gap: 0.5rem;
        }
        
        .option {
          display: flex;
          gap: 1rem;
          padding: 0.5rem 0;
          border-bottom: 1px solid var(--border-subtle);
          font-size: 0.8rem;
        }
        
        .option:last-child {
          border-bottom: none;
        }
        
        .option code {
          font-family: var(--font-mono);
          font-size: 0.75rem;
          padding: 0.15rem 0.4rem;
          background: var(--bg-elevated);
          color: var(--accent-gold);
          white-space: nowrap;
        }
        
        .option span {
          color: var(--text-muted);
        }
        
        .instructions ul {
          list-style: none;
          margin-top: 0.75rem;
        }
        
        .instructions li {
          padding: 0.5rem 0;
          font-size: 0.85rem;
          color: var(--text-muted);
          border-bottom: 1px solid var(--border-subtle);
        }
        
        .instructions li:last-child {
          border-bottom: none;
        }
        
        .instructions li code {
          font-family: var(--font-mono);
          font-size: 0.75rem;
          padding: 0.15rem 0.4rem;
          background: var(--bg-elevated);
          color: var(--accent-gold);
        }
      `}</style>
    </div>
  );
}
