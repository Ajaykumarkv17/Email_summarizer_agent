/**
 * Type definitions for the Email Agent frontend.
 */

export type PriorityLevel = 'critical' | 'high' | 'medium' | 'low';

export interface EmailMetadata {
  message_id: string;
  thread_id: string;
  sender: string;
  sender_name: string;
  recipients: string[];
  subject: string;
  date: string;
  labels: string[];
  snippet: string;
  has_attachments: boolean;
}

export interface Email {
  metadata: EmailMetadata;
  body_plain: string;
  body_html?: string;
  attachments: Record<string, unknown>[];
}

export interface EmailSummary {
  key_points: string[];
  sender_context: string;
  urgency_level: string;
  sentiment: string;
  category: string;
}

export interface Recommendation {
  email_id: string;
  action_type: string;
  suggestion: string;
  priority: number;
  deadline?: string;
}

export interface ActionItem {
  email_id: string;
  task: string;
  deadline?: string;
  assignee?: string;
  status: string;
}

export interface EmailAnalysis {
  summary?: EmailSummary;
  recommendations: Recommendation[];
  action_items: ActionItem[];
  priority: PriorityLevel;
}

export interface EmailWithAnalysis {
  email: Email;
  analysis?: EmailAnalysis;
}

export interface EmailListResponse {
  emails: EmailWithAnalysis[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

export interface EmailDetailResponse {
  email: Email;
  summary: EmailSummary;
  recommendations: Recommendation[];
  action_items: ActionItem[];
  priority: PriorityLevel;
}

export interface DigestResponse {
  date: string;
  total_emails: number;
  by_priority: {
    critical?: number;
    high?: number;
    medium?: number;
    low?: number;
  };
  top_action_items: ActionItem[];
  key_recommendations: Recommendation[];
  summary: string;
}

export interface ChatRequest {
  message: string;
  session_id?: string;
}

export interface ChatResponse {
  response: string;
  session_id: string;
}

export interface UserInfo {
  user_id: string;
  email: string;
  display_name?: string;
}
