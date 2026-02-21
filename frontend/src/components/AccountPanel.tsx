import { Youtube, MessageCircle, Link, Unlink, CheckCircle } from 'lucide-react';
import { Account } from '../types';
import { getYouTubeAuthUrl, getRedditAuthUrl } from '../api';

interface AccountPanelProps {
  accounts: Account[];
  onDisconnect: (platform: string) => void;
}

export function AccountPanel({ accounts, onDisconnect }: AccountPanelProps) {
  const youtube = accounts.find(a => a.platform === 'youtube');
  const reddit = accounts.find(a => a.platform === 'reddit');
  
  return (
    <div className="account-panel">
      <h3>Connected Accounts</h3>
      <p className="panel-desc">Link accounts to reply directly from this dashboard</p>
      
      <div className="accounts">
        <div className={`account-card ${youtube?.connected ? 'connected' : ''}`}>
          <div className="account-icon youtube">
            <Youtube size={20} />
          </div>
          <div className="account-info">
            <span className="platform">YouTube</span>
            {youtube?.connected ? (
              <span className="username">
                <CheckCircle size={12} /> {youtube.username}
              </span>
            ) : (
              <span className="status">Not connected</span>
            )}
          </div>
          {youtube?.connected ? (
            <button onClick={() => onDisconnect('youtube')} className="disconnect">
              <Unlink size={12} /> Disconnect
            </button>
          ) : (
            <a href={getYouTubeAuthUrl()} className="connect-btn">
              <Link size={12} /> Connect
            </a>
          )}
        </div>
        
        <div className={`account-card ${reddit?.connected ? 'connected' : ''}`}>
          <div className="account-icon reddit">
            <MessageCircle size={20} />
          </div>
          <div className="account-info">
            <span className="platform">Reddit</span>
            {reddit?.connected ? (
              <span className="username">
                <CheckCircle size={12} /> u/{reddit.username}
              </span>
            ) : (
              <span className="status">Not connected</span>
            )}
          </div>
          {reddit?.connected ? (
            <button onClick={() => onDisconnect('reddit')} className="disconnect">
              <Unlink size={12} /> Disconnect
            </button>
          ) : (
            <a href={getRedditAuthUrl()} className="connect-btn">
              <Link size={12} /> Connect
            </a>
          )}
        </div>
      </div>
      
      <style>{`
        .account-panel {
          background: var(--bg-card);
          border: 1px solid var(--border-subtle);
          padding: 1.5rem;
          margin-bottom: 2rem;
        }
        
        .account-panel h3 {
          font-size: 1rem;
          margin-bottom: 0.25rem;
          color: var(--text-primary);
        }
        
        .panel-desc {
          font-size: 0.85rem;
          color: var(--text-muted);
          margin-bottom: 1.25rem;
        }
        
        .accounts {
          display: flex;
          gap: 1rem;
        }
        
        .account-card {
          flex: 1;
          display: flex;
          align-items: center;
          gap: 1rem;
          padding: 1rem;
          background: var(--bg-secondary);
          border: 1px solid var(--border-subtle);
          transition: border-color 0.2s;
        }
        
        .account-card.connected {
          border-color: var(--accent-gold-dim);
        }
        
        .account-icon {
          width: 40px;
          height: 40px;
          display: flex;
          align-items: center;
          justify-content: center;
          border-radius: 50%;
        }
        
        .account-icon.youtube {
          background: rgba(255, 0, 0, 0.15);
          color: var(--youtube-red);
        }
        
        .account-icon.reddit {
          background: rgba(255, 69, 0, 0.15);
          color: var(--reddit-orange);
        }
        
        .account-info {
          flex: 1;
        }
        
        .account-info .platform {
          display: block;
          font-weight: 600;
          font-size: 0.9rem;
        }
        
        .account-info .username {
          display: flex;
          align-items: center;
          gap: 0.35rem;
          font-family: var(--font-mono);
          font-size: 0.75rem;
          color: var(--accent-gold);
        }
        
        .account-info .status {
          font-family: var(--font-mono);
          font-size: 0.75rem;
          color: var(--text-muted);
        }
        
        .connect-btn {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.5rem 1rem;
          font-family: var(--font-mono);
          font-size: 0.7rem;
          text-transform: uppercase;
          letter-spacing: 0.1em;
          border: 1px solid var(--border-accent);
          color: var(--text-secondary);
          transition: all 0.2s;
        }
        
        .connect-btn:hover {
          background: var(--bg-elevated);
          color: var(--text-primary);
          border-color: var(--accent-gold-dim);
        }
        
        .disconnect {
          padding: 0.5rem 1rem;
          font-size: 0.65rem;
          border-color: var(--accent-red-muted);
          color: var(--accent-red);
        }
        
        .disconnect:hover {
          background: var(--accent-red-muted);
          color: var(--text-primary);
        }
        
        @media (max-width: 640px) {
          .accounts {
            flex-direction: column;
          }
        }
      `}</style>
    </div>
  );
}
