'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import Link from 'next/link';
import { useAuth } from '@/lib/auth-context';
import { apiRequest, isAuthenticated } from '@/lib/api';
import { EmailDetailResponse, PriorityLevel } from '@/lib/types';
import Header from '@/components/Header';
import PriorityBadge from '@/components/PriorityBadge';
import LoadingSpinner from '@/components/LoadingSpinner';

export default function EmailDetailPage() {
  const router = useRouter();
  const params = useParams();
  const { isLoading: authLoading } = useAuth();
  const [emailDetail, setEmailDetail] = useState<EmailDetailResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const emailId = params.id as string;

  useEffect(() => {
    if (!authLoading && !isAuthenticated()) {
      router.push('/login');
    }
  }, [authLoading, router]);

  useEffect(() => {
    if (authLoading || !isAuthenticated() || !emailId) return;

    const fetchEmail = async () => {
      setIsLoading(true);
      setError(null);

      try {
        const data = await apiRequest<EmailDetailResponse>(
          `/api/emails/${encodeURIComponent(emailId)}`
        );
        setEmailDetail(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load email');
      } finally {
        setIsLoading(false);
      }
    };

    fetchEmail();
  }, [authLoading, emailId]);

  if (authLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Back Button */}
        <Link
          href="/dashboard"
          className="inline-flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900 mb-6"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M15 19l-7-7 7-7"
            />
          </svg>
          Back to Dashboard
        </Link>

        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-sm text-red-600">{error}</p>
          </div>
        )}

        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <LoadingSpinner size="lg" />
          </div>
        ) : emailDetail ? (
          <div className="space-y-6">
            {/* Email Header */}
            <div className="bg-white rounded-lg border border-gray-200 p-6">
              <div className="flex items-start justify-between gap-4 mb-4">
                <div>
                  <h1 className="text-xl font-semibold text-gray-900 mb-2">
                    {emailDetail.email.metadata.subject}
                  </h1>
                  <div className="flex items-center gap-4 text-sm text-gray-600">
                    <span>
                      From:{' '}
                      <span className="font-medium text-gray-900">
                        {emailDetail.email.metadata.sender_name || emailDetail.email.metadata.sender}
                      </span>
                    </span>
                    <span>
                      {new Date(emailDetail.email.metadata.date).toLocaleString()}
                    </span>
                  </div>
                </div>
                <PriorityBadge priority={emailDetail.priority} size="md" />
              </div>

              {/* Labels */}
              {emailDetail.email.metadata.labels.length > 0 && (
                <div className="flex items-center gap-2 flex-wrap">
                  {emailDetail.email.metadata.labels.map((label) => (
                    <span
                      key={label}
                      className="px-2 py-1 text-xs bg-gray-100 text-gray-600 rounded"
                    >
                      {label}
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* AI Summary */}
            {emailDetail.summary && Object.keys(emailDetail.summary).length > 0 && (
              <div className="bg-primary-50 rounded-lg border border-primary-200 p-6">
                <div className="flex items-center gap-2 mb-4">
                  <svg
                    className="w-5 h-5 text-primary-600"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                    />
                  </svg>
                  <h2 className="text-lg font-semibold text-primary-900">
                    AI Summary
                  </h2>
                </div>

                {/* Key Points */}
                {emailDetail.summary.key_points && emailDetail.summary.key_points.length > 0 && (
                  <div className="mb-4">
                    <h3 className="text-sm font-medium text-primary-800 mb-2">
                      Key Points
                    </h3>
                    <ul className="space-y-1">
                      {emailDetail.summary.key_points.map((point, idx) => (
                        <li key={idx} className="flex items-start gap-2 text-sm text-primary-700">
                          <span className="text-primary-500">•</span>
                          {point}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Metadata */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
                  {emailDetail.summary.urgency_level && (
                    <div>
                      <span className="text-primary-600">Urgency:</span>{' '}
                      <span className="font-medium text-primary-900 capitalize">
                        {emailDetail.summary.urgency_level}
                      </span>
                    </div>
                  )}
                  {emailDetail.summary.sentiment && (
                    <div>
                      <span className="text-primary-600">Sentiment:</span>{' '}
                      <span className="font-medium text-primary-900 capitalize">
                        {emailDetail.summary.sentiment}
                      </span>
                    </div>
                  )}
                  {emailDetail.summary.category && (
                    <div>
                      <span className="text-primary-600">Category:</span>{' '}
                      <span className="font-medium text-primary-900 capitalize">
                        {emailDetail.summary.category}
                      </span>
                    </div>
                  )}
                  {emailDetail.summary.sender_context && (
                    <div>
                      <span className="text-primary-600">Sender:</span>{' '}
                      <span className="font-medium text-primary-900">
                        {emailDetail.summary.sender_context}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Recommendations */}
            {emailDetail.recommendations.length > 0 && (
              <div className="bg-white rounded-lg border border-gray-200 p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">
                  Recommendations
                </h2>
                <div className="space-y-4">
                  {emailDetail.recommendations.map((rec, idx) => (
                    <div
                      key={idx}
                      className="flex items-start gap-4 p-4 bg-gray-50 rounded-lg"
                    >
                      <div className="w-8 h-8 bg-primary-100 text-primary-600 rounded-full flex items-center justify-center flex-shrink-0">
                        <ActionIcon actionType={rec.action_type} />
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="font-medium text-gray-900 capitalize">
                            {rec.action_type.replace('_', ' ')}
                          </span>
                          <span className="text-xs text-gray-500">
                            Priority: {rec.priority}/10
                          </span>
                        </div>
                        <p className="text-sm text-gray-600">{rec.suggestion}</p>
                        {rec.deadline && (
                          <p className="text-xs text-gray-500 mt-1">
                            Deadline: {new Date(rec.deadline).toLocaleDateString()}
                          </p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Action Items */}
            {emailDetail.action_items.length > 0 && (
              <div className="bg-white rounded-lg border border-gray-200 p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">
                  Action Items
                </h2>
                <div className="space-y-3">
                  {emailDetail.action_items.map((item, idx) => (
                    <div
                      key={idx}
                      className="flex items-start gap-3 p-3 border border-gray-100 rounded-lg"
                    >
                      <input
                        type="checkbox"
                        checked={item.status === 'completed'}
                        readOnly
                        className="mt-1 w-4 h-4 text-primary-600 rounded border-gray-300"
                      />
                      <div className="flex-1">
                        <p className="text-sm text-gray-900">{item.task}</p>
                        <div className="flex items-center gap-4 mt-1 text-xs text-gray-500">
                          {item.deadline && (
                            <span>Due: {new Date(item.deadline).toLocaleDateString()}</span>
                          )}
                          {item.assignee && <span>Assignee: {item.assignee}</span>}
                          <span className="capitalize">Status: {item.status}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Email Content */}
            <div className="bg-white rounded-lg border border-gray-200 p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                Email Content
              </h2>
              <div className="prose prose-sm max-w-none">
                <pre className="whitespace-pre-wrap font-sans text-sm text-gray-700 bg-gray-50 p-4 rounded-lg">
                  {emailDetail.email.body_plain}
                </pre>
              </div>
            </div>
          </div>
        ) : (
          <div className="text-center py-12 bg-white rounded-lg border border-gray-200">
            <p className="text-gray-600">Email not found</p>
          </div>
        )}
      </main>
    </div>
  );
}

function ActionIcon({ actionType }: { actionType: string }) {
  switch (actionType) {
    case 'reply':
      return (
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6"
          />
        </svg>
      );
    case 'forward':
      return (
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M13 7l5 5m0 0l-5 5m5-5H6"
          />
        </svg>
      );
    case 'archive':
      return (
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"
          />
        </svg>
      );
    case 'follow_up':
      return (
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
      );
    case 'delegate':
      return (
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
          />
        </svg>
      );
    default:
      return (
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
      );
  }
}
