'use client';

import { useEffect, useState, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/lib/auth-context';
import { apiRequest, isAuthenticated, syncEmails } from '@/lib/api';
import { DigestResponse, EmailListResponse, EmailWithAnalysis, PriorityLevel } from '@/lib/types';
import Header from '@/components/Header';
import EmailCard from '@/components/EmailCard';
import PriorityBadge from '@/components/PriorityBadge';
import LoadingSpinner from '@/components/LoadingSpinner';
import ChatInterface from '@/components/ChatInterface';

export default function DashboardPage() {
  const router = useRouter();
  const { isLoading: authLoading } = useAuth();
  const [digest, setDigest] = useState<DigestResponse | null>(null);
  const [emails, setEmails] = useState<EmailWithAnalysis[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSyncing, setIsSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedPriority, setSelectedPriority] = useState<PriorityLevel | 'all'>('all');
  const [isChatOpen, setIsChatOpen] = useState(false);

  useEffect(() => {
    if (!authLoading && !isAuthenticated()) {
      router.push('/login');
    }
  }, [authLoading, router]);

  const fetchData = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      // Fetch digest and emails in parallel
      const [digestData, emailsData] = await Promise.all([
        apiRequest<DigestResponse>('/api/digest').catch(() => null),
        apiRequest<EmailListResponse>('/api/emails?page=1&page_size=50'),
      ]);

      setDigest(digestData);
      setEmails(emailsData.emails);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load data');
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Auto-sync on first load if no emails exist
  const performInitialSync = useCallback(async () => {
    // Check if this is first visit (no emails synced yet)
    const hasInitialSync = localStorage.getItem('initial_sync_done');
    if (hasInitialSync) return;

    setIsSyncing(true);
    try {
      await syncEmails();
      localStorage.setItem('initial_sync_done', 'true');
      await fetchData(); // Refresh data after sync
    } catch (err) {
      console.error('Initial sync failed:', err);
    } finally {
      setIsSyncing(false);
    }
  }, [fetchData]);

  useEffect(() => {
    if (authLoading || !isAuthenticated()) return;

    const initDashboard = async () => {
      await fetchData();
      // Check if we need initial sync (no emails loaded)
      const emailsData = await apiRequest<EmailListResponse>('/api/emails?page=1&page_size=1').catch(() => ({ emails: [] }));
      if (emailsData.emails.length === 0) {
        await performInitialSync();
      }
    };

    initDashboard();
  }, [authLoading, fetchData, performInitialSync]);

  // Filter emails by priority
  const filteredEmails = selectedPriority === 'all'
    ? emails
    : emails.filter((e) => e.analysis?.priority === selectedPriority);

  // Group emails by priority for display
  const emailsByPriority = {
    critical: emails.filter((e) => e.analysis?.priority === 'critical'),
    high: emails.filter((e) => e.analysis?.priority === 'high'),
    medium: emails.filter((e) => e.analysis?.priority === 'medium'),
    low: emails.filter((e) => e.analysis?.priority === 'low'),
  };

  if (authLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header onSyncComplete={fetchData} />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Page Title */}
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600 mt-1">
            Your AI-powered email overview
          </p>
        </div>

        {/* Initial Sync Banner */}
        {isSyncing && (
          <div className="mb-6 p-4 bg-primary-50 border border-primary-200 rounded-lg flex items-center gap-3">
            <LoadingSpinner size="sm" />
            <p className="text-sm text-primary-700">
              Syncing your emails for the first time. This may take a moment...
            </p>
          </div>
        )}

        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-sm text-red-600">{error}</p>
          </div>
        )}

        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <LoadingSpinner size="lg" />
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Main Content - Email List */}
            <div className="lg:col-span-2 space-y-6">
              {/* Priority Filter */}
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-sm text-gray-600">Filter:</span>
                <button
                  onClick={() => setSelectedPriority('all')}
                  className={`px-3 py-1 text-sm rounded-full transition-colors ${
                    selectedPriority === 'all'
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  All ({emails.length})
                </button>
                {(['critical', 'high', 'medium', 'low'] as PriorityLevel[]).map((priority) => (
                  <button
                    key={priority}
                    onClick={() => setSelectedPriority(priority)}
                    className={`px-3 py-1 text-sm rounded-full transition-colors ${
                      selectedPriority === priority
                        ? 'bg-primary-600 text-white'
                        : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                    }`}
                  >
                    {priority.charAt(0).toUpperCase() + priority.slice(1)} (
                    {emailsByPriority[priority].length})
                  </button>
                ))}
              </div>

              {/* Email List */}
              <div className="space-y-3">
                {filteredEmails.length === 0 ? (
                  <div className="text-center py-12 bg-white rounded-lg border border-gray-200">
                    <svg
                      className="w-12 h-12 text-gray-400 mx-auto mb-4"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                      />
                    </svg>
                    <p className="text-gray-600">No emails found</p>
                  </div>
                ) : (
                  filteredEmails.map((email) => (
                    <EmailCard key={email.email.metadata.message_id} email={email} />
                  ))
                )}
              </div>
            </div>

            {/* Sidebar - Digest Summary */}
            <div className="space-y-6">
              {/* Daily Digest Card */}
              <div className="bg-white rounded-lg border border-gray-200 p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">
                  Daily Digest
                </h2>

                {digest ? (
                  <>
                    {/* Priority Breakdown */}
                    <div className="mb-6">
                      <h3 className="text-sm font-medium text-gray-700 mb-3">
                        Emails by Priority
                      </h3>
                      <div className="space-y-2">
                        {(['critical', 'high', 'medium', 'low'] as PriorityLevel[]).map(
                          (priority) => (
                            <div
                              key={priority}
                              className="flex items-center justify-between"
                            >
                              <PriorityBadge priority={priority} />
                              <span className="text-sm text-gray-600">
                                {digest.by_priority[priority] || 0}
                              </span>
                            </div>
                          )
                        )}
                      </div>
                    </div>

                    {/* Summary */}
                    {digest.summary && (
                      <div className="mb-6">
                        <h3 className="text-sm font-medium text-gray-700 mb-2">
                          Summary
                        </h3>
                        <p className="text-sm text-gray-600">{digest.summary}</p>
                      </div>
                    )}

                    {/* Top Action Items */}
                    {digest.top_action_items.length > 0 && (
                      <div>
                        <h3 className="text-sm font-medium text-gray-700 mb-3">
                          Top Action Items
                        </h3>
                        <ul className="space-y-2">
                          {digest.top_action_items.slice(0, 5).map((item, idx) => (
                            <li
                              key={idx}
                              className="flex items-start gap-2 text-sm"
                            >
                              <span className="w-5 h-5 bg-primary-100 text-primary-600 rounded-full flex items-center justify-center flex-shrink-0 text-xs font-medium">
                                {idx + 1}
                              </span>
                              <span className="text-gray-600">{item.task}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </>
                ) : (
                  <p className="text-sm text-gray-500">
                    No digest available for today. Sync your emails to generate one.
                  </p>
                )}
              </div>

              {/* Quick Stats */}
              <div className="bg-white rounded-lg border border-gray-200 p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">
                  Quick Stats
                </h2>
                <div className="grid grid-cols-2 gap-4">
                  <div className="text-center p-3 bg-gray-50 rounded-lg">
                    <div className="text-2xl font-bold text-gray-900">
                      {emails.length}
                    </div>
                    <div className="text-xs text-gray-600">Total Emails</div>
                  </div>
                  <div className="text-center p-3 bg-red-50 rounded-lg">
                    <div className="text-2xl font-bold text-red-600">
                      {emailsByPriority.critical.length}
                    </div>
                    <div className="text-xs text-gray-600">Critical</div>
                  </div>
                  <div className="text-center p-3 bg-orange-50 rounded-lg">
                    <div className="text-2xl font-bold text-orange-600">
                      {emailsByPriority.high.length}
                    </div>
                    <div className="text-xs text-gray-600">High Priority</div>
                  </div>
                  <div className="text-center p-3 bg-green-50 rounded-lg">
                    <div className="text-2xl font-bold text-green-600">
                      {digest?.top_action_items.length || 0}
                    </div>
                    <div className="text-xs text-gray-600">Action Items</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Floating Chat Button */}
        <button
          onClick={() => setIsChatOpen(true)}
          className="fixed bottom-6 right-6 w-14 h-14 bg-primary-600 text-white rounded-full shadow-lg hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all hover:scale-105"
          aria-label="Open chat"
        >
          <svg
            className="w-6 h-6 mx-auto"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"
            />
          </svg>
        </button>

        {/* Chat Modal */}
        {isChatOpen && (
          <div className="fixed inset-0 z-50 flex items-end justify-end p-4 sm:p-6">
            {/* Backdrop */}
            <div
              className="fixed inset-0 bg-black/20"
              onClick={() => setIsChatOpen(false)}
            />
            
            {/* Chat Panel */}
            <div className="relative w-full max-w-md h-[600px] max-h-[80vh] flex flex-col">
              <button
                onClick={() => setIsChatOpen(false)}
                className="absolute -top-2 -right-2 w-8 h-8 bg-white rounded-full shadow-md flex items-center justify-center text-gray-500 hover:text-gray-700 z-10"
                aria-label="Close chat"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
              <ChatInterface className="h-full shadow-xl" />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
