import Link from 'next/link';
import { EmailWithAnalysis, PriorityLevel } from '@/lib/types';
import PriorityBadge from './PriorityBadge';

interface EmailCardProps {
  email: EmailWithAnalysis;
}

export default function EmailCard({ email }: EmailCardProps) {
  const { metadata } = email.email;
  const priority = email.analysis?.priority || 'medium';
  const date = new Date(metadata.date);
  
  // Format email ID for URL (date#message_id)
  const emailId = `${date.toISOString().split('T')[0]}#${metadata.message_id}`;

  return (
    <Link
      href={`/emails/${encodeURIComponent(emailId)}`}
      className="block bg-white rounded-lg border border-gray-200 p-4 hover:border-primary-300 hover:shadow-sm transition-all"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          {/* Sender and Date */}
          <div className="flex items-center gap-2 mb-1">
            <span className="font-medium text-gray-900 truncate">
              {metadata.sender_name || metadata.sender}
            </span>
            <span className="text-xs text-gray-500 flex-shrink-0">
              {formatDate(date)}
            </span>
          </div>

          {/* Subject */}
          <h3 className="text-sm font-medium text-gray-900 truncate mb-1">
            {metadata.subject}
          </h3>

          {/* Snippet */}
          <p className="text-sm text-gray-600 line-clamp-2">
            {metadata.snippet}
          </p>

          {/* Labels */}
          {metadata.labels.length > 0 && (
            <div className="flex items-center gap-1 mt-2">
              {metadata.labels.slice(0, 3).map((label) => (
                <span
                  key={label}
                  className="px-2 py-0.5 text-xs bg-gray-100 text-gray-600 rounded"
                >
                  {label}
                </span>
              ))}
              {metadata.labels.length > 3 && (
                <span className="text-xs text-gray-500">
                  +{metadata.labels.length - 3}
                </span>
              )}
            </div>
          )}
        </div>

        {/* Priority Badge */}
        <div className="flex-shrink-0">
          <PriorityBadge priority={priority as PriorityLevel} />
        </div>
      </div>

      {/* Attachments indicator */}
      {metadata.has_attachments && (
        <div className="flex items-center gap-1 mt-2 text-xs text-gray-500">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"
            />
          </svg>
          <span>Has attachments</span>
        </div>
      )}
    </Link>
  );
}

function formatDate(date: Date): string {
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  const days = Math.floor(diff / (1000 * 60 * 60 * 24));

  if (days === 0) {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } else if (days === 1) {
    return 'Yesterday';
  } else if (days < 7) {
    return date.toLocaleDateString([], { weekday: 'short' });
  } else {
    return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
  }
}
