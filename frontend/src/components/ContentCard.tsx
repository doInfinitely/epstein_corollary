import { useState } from 'react';
import { 
  Youtube, MessageCircle, ExternalLink, ThumbsUp, 
  MessageSquare, Eye, Send, X, Clock, User
} from 'lucide-react';
import { ContentItem, Account } from '../types';
import { postReply } from '../api';

interface ContentCardProps {
  item: ContentItem;
  accounts: Account[];
  index: number;
}

export function ContentCard({ item, accounts, index }: ContentCardProps) {
  const [showReply, setShowReply] = useState(false);
  const [replyText, setReplyText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [replyResult, setReplyResult] = useState<{ success: boolean; message: string } | null>(null);
  
  const isYouTube = item.platform === 'youtube';
  const isComment = item.content_type.includes('comment');
  const account = accounts.find(a => a.platform === item.platform);
  const canReply = account?.connected;
  
  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return null;
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric', 
      year: 'numeric' 
    });
  };
  
  const handleSubmitReply = async () => {
    if (!replyText.trim()) return;
    
    setSubmitting(true);
    setReplyResult(null);
    
    try {
      const result = await postReply(item.external_id, replyText);
      setReplyResult({ success: true, message: result.message });
      setReplyText('');
      setTimeout(() => {
        setShowReply(false);
        setReplyResult(null);
      }, 2000);
    } catch (err) {
      setReplyResult({ 
        success: false, 
        message: err instanceof Error ? err.message : 'Failed to post reply' 
      });
    } finally {
      setSubmitting(false);
    }
  };
  
  const staggerClass = `stagger-${(index % 8) + 1}`;
  
  return (
    <article className={`content-card animate-fade-in ${staggerClass} ${isComment ? 'comment' : ''}`}>
      {/* Platform badge */}
      <div className={`platform-badge ${item.platform}`}>
        {isYouTube ? <Youtube size={12} /> : <MessageCircle size={12} />}
        <span>{isYouTube ? 'YouTube' : 'Reddit'}</span>
        <span className="type-label">
          {item.content_type === 'video' && 'Video'}
          {item.content_type === 'post' && 'Post'}
          {item.content_type === 'youtube_comment' && 'Comment'}
          {item.content_type === 'reddit_comment' && 'Comment'}
        </span>
      </div>
      
      {/* Thumbnail for videos/posts */}
      {item.thumbnail_url && !isComment && (
        <div className="thumbnail">
          <img src={item.thumbnail_url} alt="" />
          <div className="thumbnail-overlay">
            <a href={item.url} target="_blank" rel="noopener noreferrer">
              <ExternalLink size={20} />
            </a>
          </div>
        </div>
      )}
      
      {/* Content */}
      <div className="card-content">
        {item.title && (
          <h3 className="title">
            <a href={item.url} target="_blank" rel="noopener noreferrer">
              {item.title}
            </a>
          </h3>
        )}
        
        {item.body && (
          <p className="body">
            {item.body.length > 300 ? item.body.slice(0, 300) + '...' : item.body}
          </p>
        )}
        
        {/* Meta info */}
        <div className="meta">
          {item.author && (
            <a href={item.author_url || '#'} className="author" target="_blank" rel="noopener noreferrer">
              <User size={12} />
              {item.author}
            </a>
          )}
          
          {item.published_at && (
            <span className="date">
              <Clock size={12} />
              {formatDate(item.published_at)}
            </span>
          )}
        </div>
        
        {/* Stats */}
        <div className="stats">
          {item.score > 0 && (
            <span className="stat">
              <ThumbsUp size={12} />
              {item.score.toLocaleString()}
            </span>
          )}
          
          {item.reply_count > 0 && (
            <span className="stat">
              <MessageSquare size={12} />
              {item.reply_count.toLocaleString()}
            </span>
          )}
          
          {item.view_count > 0 && (
            <span className="stat">
              <Eye size={12} />
              {item.view_count.toLocaleString()}
            </span>
          )}
          
          <span className="relevance" title={item.relevance_reason || ''}>
            {item.relevance_score}% relevant
          </span>
        </div>
      </div>
      
      {/* Actions */}
      <div className="card-actions">
        <a href={item.url} target="_blank" rel="noopener noreferrer" className="action-btn">
          <ExternalLink size={14} />
          View Original
        </a>
        
        {canReply && !showReply && (
          <button onClick={() => setShowReply(true)} className="action-btn reply">
            <Send size={14} />
            Reply
          </button>
        )}
        
        {!canReply && (
          <span className="connect-hint">
            Connect {isYouTube ? 'YouTube' : 'Reddit'} to reply
          </span>
        )}
      </div>
      
      {/* Reply form */}
      {showReply && (
        <div className="reply-form">
          <div className="reply-header">
            <span>Reply as {account?.username}</span>
            <button onClick={() => setShowReply(false)} className="close-btn">
              <X size={14} />
            </button>
          </div>
          
          <textarea 
            value={replyText}
            onChange={(e) => setReplyText(e.target.value)}
            placeholder={`Write your ${isComment ? 'reply' : 'comment'}...`}
            disabled={submitting}
          />
          
          {replyResult && (
            <div className={`reply-result ${replyResult.success ? 'success' : 'error'}`}>
              {replyResult.message}
            </div>
          )}
          
          <button 
            onClick={handleSubmitReply} 
            disabled={submitting || !replyText.trim()}
            className="submit-reply"
          >
            {submitting ? 'Posting...' : 'Post Reply'}
          </button>
        </div>
      )}
      
      <style>{`
        .content-card {
          background: var(--bg-card);
          border: 1px solid var(--border-subtle);
          transition: border-color 0.3s, transform 0.3s;
          opacity: 0;
          display: flex;
          flex-direction: column;
        }
        
        .content-card:hover {
          border-color: var(--border-accent);
          transform: translateY(-2px);
        }
        
        .content-card.comment {
          border-left: 3px solid var(--accent-gold-dim);
        }
        
        .platform-badge {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.75rem 1rem;
          font-family: var(--font-mono);
          font-size: 0.65rem;
          text-transform: uppercase;
          letter-spacing: 0.1em;
          border-bottom: 1px solid var(--border-subtle);
        }
        
        .platform-badge.youtube {
          color: var(--youtube-red);
        }
        
        .platform-badge.reddit {
          color: var(--reddit-orange);
        }
        
        .type-label {
          margin-left: auto;
          color: var(--text-muted);
        }
        
        .thumbnail {
          position: relative;
          aspect-ratio: 16/9;
          overflow: hidden;
          background: var(--bg-secondary);
        }
        
        .thumbnail img {
          width: 100%;
          height: 100%;
          object-fit: cover;
          transition: transform 0.3s;
        }
        
        .content-card:hover .thumbnail img {
          transform: scale(1.05);
        }
        
        .thumbnail-overlay {
          position: absolute;
          inset: 0;
          background: rgba(0, 0, 0, 0.6);
          display: flex;
          align-items: center;
          justify-content: center;
          opacity: 0;
          transition: opacity 0.3s;
        }
        
        .thumbnail:hover .thumbnail-overlay {
          opacity: 1;
        }
        
        .thumbnail-overlay a {
          width: 50px;
          height: 50px;
          border-radius: 50%;
          background: var(--accent-gold);
          color: var(--bg-primary);
          display: flex;
          align-items: center;
          justify-content: center;
          transition: transform 0.2s;
        }
        
        .thumbnail-overlay a:hover {
          transform: scale(1.1);
        }
        
        .card-content {
          padding: 1rem;
          flex: 1;
        }
        
        .title {
          font-size: 1rem;
          font-weight: 600;
          line-height: 1.4;
          margin-bottom: 0.5rem;
        }
        
        .title a {
          color: var(--text-primary);
        }
        
        .title a:hover {
          color: var(--accent-gold);
        }
        
        .body {
          font-size: 0.9rem;
          color: var(--text-secondary);
          line-height: 1.6;
          margin-bottom: 1rem;
        }
        
        .meta {
          display: flex;
          flex-wrap: wrap;
          gap: 1rem;
          margin-bottom: 0.75rem;
        }
        
        .author, .date {
          display: flex;
          align-items: center;
          gap: 0.35rem;
          font-family: var(--font-mono);
          font-size: 0.7rem;
          color: var(--text-muted);
        }
        
        .author:hover {
          color: var(--accent-gold);
        }
        
        .stats {
          display: flex;
          flex-wrap: wrap;
          gap: 1rem;
          padding-top: 0.75rem;
          border-top: 1px solid var(--border-subtle);
        }
        
        .stat {
          display: flex;
          align-items: center;
          gap: 0.35rem;
          font-family: var(--font-mono);
          font-size: 0.7rem;
          color: var(--text-muted);
        }
        
        .relevance {
          margin-left: auto;
          font-family: var(--font-mono);
          font-size: 0.65rem;
          color: var(--accent-gold);
          cursor: help;
        }
        
        .card-actions {
          display: flex;
          gap: 0.5rem;
          padding: 0.75rem 1rem;
          border-top: 1px solid var(--border-subtle);
          background: var(--bg-secondary);
        }
        
        .action-btn {
          display: flex;
          align-items: center;
          gap: 0.4rem;
          padding: 0.4rem 0.75rem;
          font-family: var(--font-mono);
          font-size: 0.65rem;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          border: 1px solid var(--border-accent);
          background: transparent;
          color: var(--text-muted);
          cursor: pointer;
          transition: all 0.2s;
        }
        
        .action-btn:hover {
          color: var(--text-primary);
          border-color: var(--accent-gold-dim);
        }
        
        .action-btn.reply {
          border-color: var(--accent-gold-dim);
          color: var(--accent-gold);
        }
        
        .action-btn.reply:hover {
          background: var(--accent-gold-dim);
          color: var(--text-primary);
        }
        
        .connect-hint {
          font-family: var(--font-mono);
          font-size: 0.6rem;
          color: var(--text-muted);
          font-style: italic;
          align-self: center;
          margin-left: auto;
        }
        
        .reply-form {
          padding: 1rem;
          background: var(--bg-secondary);
          border-top: 1px solid var(--accent-gold-dim);
        }
        
        .reply-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 0.75rem;
          font-family: var(--font-mono);
          font-size: 0.7rem;
          color: var(--accent-gold);
        }
        
        .close-btn {
          padding: 0.25rem;
          border: none;
          background: transparent;
          color: var(--text-muted);
          cursor: pointer;
        }
        
        .close-btn:hover {
          color: var(--text-primary);
        }
        
        .reply-form textarea {
          margin-bottom: 0.75rem;
        }
        
        .reply-result {
          padding: 0.5rem;
          margin-bottom: 0.75rem;
          font-family: var(--font-mono);
          font-size: 0.75rem;
          text-align: center;
        }
        
        .reply-result.success {
          background: rgba(34, 197, 94, 0.1);
          border: 1px solid rgba(34, 197, 94, 0.3);
          color: #22c55e;
        }
        
        .reply-result.error {
          background: rgba(239, 68, 68, 0.1);
          border: 1px solid rgba(239, 68, 68, 0.3);
          color: #ef4444;
        }
        
        .submit-reply {
          width: 100%;
          background: var(--accent-gold-dim);
          border-color: var(--accent-gold);
          color: var(--text-primary);
        }
        
        .submit-reply:hover:not(:disabled) {
          background: var(--accent-gold);
          color: var(--bg-primary);
        }
      `}</style>
    </article>
  );
}
