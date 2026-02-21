import { Filter } from 'lucide-react';

interface FilterBarProps {
  platform: string;
  contentType: string;
  onPlatformChange: (platform: string) => void;
  onContentTypeChange: (type: string) => void;
}

export function FilterBar({ platform, contentType, onPlatformChange, onContentTypeChange }: FilterBarProps) {
  return (
    <div className="filter-bar">
      <div className="filter-label">
        <Filter size={14} />
        <span>Filter</span>
      </div>
      
      <div className="filter-group">
        <label>Platform</label>
        <div className="filter-buttons">
          <button 
            className={platform === '' ? 'active' : ''} 
            onClick={() => onPlatformChange('')}
          >
            All
          </button>
          <button 
            className={platform === 'youtube' ? 'active youtube' : ''} 
            onClick={() => onPlatformChange('youtube')}
          >
            YouTube
          </button>
          <button 
            className={platform === 'reddit' ? 'active reddit' : ''} 
            onClick={() => onPlatformChange('reddit')}
          >
            Reddit
          </button>
        </div>
      </div>
      
      <div className="filter-group">
        <label>Type</label>
        <div className="filter-buttons">
          <button 
            className={contentType === '' ? 'active' : ''} 
            onClick={() => onContentTypeChange('')}
          >
            All
          </button>
          <button 
            className={contentType === 'video' ? 'active' : ''} 
            onClick={() => onContentTypeChange('video')}
          >
            Videos
          </button>
          <button 
            className={contentType === 'post' ? 'active' : ''} 
            onClick={() => onContentTypeChange('post')}
          >
            Posts
          </button>
          <button 
            className={contentType === 'youtube_comment' || contentType === 'reddit_comment' ? 'active' : ''} 
            onClick={() => onContentTypeChange('youtube_comment')}
          >
            Comments
          </button>
        </div>
      </div>
      
      <style>{`
        .filter-bar {
          display: flex;
          align-items: center;
          gap: 2rem;
          padding: 1rem 1.5rem;
          background: var(--bg-card);
          border: 1px solid var(--border-subtle);
          margin-bottom: 1.5rem;
        }
        
        .filter-label {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          font-family: var(--font-mono);
          font-size: 0.7rem;
          text-transform: uppercase;
          letter-spacing: 0.15em;
          color: var(--text-muted);
        }
        
        .filter-group {
          display: flex;
          align-items: center;
          gap: 0.75rem;
        }
        
        .filter-group label {
          font-family: var(--font-mono);
          font-size: 0.65rem;
          text-transform: uppercase;
          letter-spacing: 0.1em;
          color: var(--text-muted);
        }
        
        .filter-buttons {
          display: flex;
          gap: 0;
        }
        
        .filter-buttons button {
          padding: 0.5rem 0.85rem;
          font-size: 0.65rem;
          border-right: none;
        }
        
        .filter-buttons button:last-child {
          border-right: 1px solid var(--border-accent);
        }
        
        .filter-buttons button.active {
          background: var(--bg-elevated);
          color: var(--accent-gold);
          border-color: var(--accent-gold-dim);
        }
        
        .filter-buttons button.active.youtube {
          color: var(--youtube-red);
          border-color: var(--youtube-red);
        }
        
        .filter-buttons button.active.reddit {
          color: var(--reddit-orange);
          border-color: var(--reddit-orange);
        }
        
        @media (max-width: 768px) {
          .filter-bar {
            flex-direction: column;
            align-items: flex-start;
            gap: 1rem;
          }
          
          .filter-group {
            flex-direction: column;
            align-items: flex-start;
            gap: 0.5rem;
          }
        }
      `}</style>
    </div>
  );
}
