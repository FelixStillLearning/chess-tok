import React, { useState } from 'react';
import { X, Send, Heart } from 'lucide-react';
import { Comment } from '../types';

interface CommentsDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  comments: Comment[];
  commentsCount: number;
  onAddComment: (text: string) => void;
}

export const CommentsDrawer: React.FC<CommentsDrawerProps> = ({
  isOpen,
  onClose,
  comments,
  commentsCount,
  onAddComment,
}) => {
  const [inputText, setInputText] = useState('');

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputText.trim()) return;
    onAddComment(inputText.trim());
    setInputText('');
  };

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/60 backdrop-blur-sm animate-fade-in">
      <div className="w-full max-w-md bg-neutral-900 border-t border-white/10 rounded-t-3xl shadow-2xl flex flex-col h-[65vh] overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-white/10 shrink-0">
          <span className="text-sm font-bold text-white tracking-wide">
            {commentsCount} Comments
          </span>
          <button
            onClick={onClose}
            className="p-1 rounded-full hover:bg-white/10 text-neutral-400 hover:text-white transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Comments List */}
        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4 custom-scrollbar">
          {comments.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-neutral-500 text-sm">
              <p>No comments yet.</p>
              <p className="text-xs mt-1">Be the first to share your thoughts!</p>
            </div>
          ) : (
            comments.map((comment) => (
              <div key={comment.id} className="flex gap-3 items-start">
                <img
                  src={comment.avatar}
                  alt={comment.author}
                  className="w-8 h-8 rounded-full object-cover shrink-0 mt-0.5 border border-white/10"
                />
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-neutral-300">
                      @{comment.author}
                    </span>
                    <span className="text-[10px] text-neutral-500">
                      {comment.time_ago}
                    </span>
                  </div>
                  <p className="text-xs text-neutral-200 mt-1 leading-relaxed">
                    {comment.text}
                  </p>
                </div>
                <div className="flex flex-col items-center gap-0.5 shrink-0 pt-1 text-neutral-500 hover:text-rose-500 cursor-pointer">
                  <Heart className="w-3.5 h-3.5" />
                  <span className="text-[10px] font-medium">{comment.likes}</span>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Input bar */}
        <form
          onSubmit={handleSubmit}
          className="p-3 border-t border-white/10 bg-neutral-950 flex items-center gap-2 shrink-0"
        >
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder="Add a chess comment..."
            className="flex-1 bg-neutral-800 text-white text-xs px-4 py-2.5 rounded-full border border-white/10 focus:outline-none focus:border-cyan-400 placeholder-neutral-500"
          />
          <button
            type="submit"
            disabled={!inputText.trim()}
            className="p-2.5 rounded-full bg-cyan-500 text-black hover:bg-cyan-400 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
          >
            <Send className="w-4 h-4 fill-black" />
          </button>
        </form>
      </div>
    </div>
  );
};
