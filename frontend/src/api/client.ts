/** Centralized typed API client — uses HttpOnly session cookies, never stores secrets in localStorage. */

export interface OrgSummary {
  id: string;
  slug: string;
  tier: string;
  name_uz: string;
  name_ru: string;
  name_en: string;
}

export interface PortalMeta {
  environment: string;
  organization: OrgSummary;
  organizations: OrgSummary[];
  supported_locales: string[];
  modes: { anonymous: boolean; identified: boolean; confidential: boolean };
  legal_notice: { approved: boolean; uz?: string; ru?: string; en?: string };
  categories: Array<{ id: string; code: string; name_uz: string; name_ru: string; name_en: string }>;
  departments: Array<{ id: string; code: string; name_uz: string; name_ru: string; name_en: string }>;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  organization_id: string;
  department_id: string | null;
  roles: string[];
  permissions: string[];
  mfa_enabled: boolean;
}

function readCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
  return match ? decodeURIComponent(match[2]) : null;
}

async function request<T>(url: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };
  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }
  const method = (options.method || 'GET').toUpperCase();
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const csrf = readCookie('uacp_csrf');
    if (csrf) headers['X-CSRF-Token'] = csrf;
  }
  const resp = await fetch(url, {
    ...options,
    headers,
    credentials: 'include',
  });
  const text = await resp.text();
  const data = text ? JSON.parse(text) : null;
  if (!resp.ok) {
    throw new Error(data?.detail || `Request failed (${resp.status})`);
  }
  return data as T;
}

export const api = {
  // Public (Multi-Tenant: BuxDU, Bukhara Region, Republic of Uzbekistan)
  getPortalMeta: (orgSlug?: string) =>
    request<PortalMeta>(orgSlug ? `/api/v1/public/portal-meta?org_slug=${encodeURIComponent(orgSlug)}` : '/api/v1/public/portal-meta'),
  getNetworkOverview: () => request<any>('/api/v1/public/network-overview'),
  getPublicContent: (orgSlug?: string) =>
    request<any[]>(orgSlug ? `/api/v1/public/content?org_slug=${encodeURIComponent(orgSlug)}` : '/api/v1/public/content'),
  getPublicStats: (orgSlug?: string) =>
    request<any>(orgSlug ? `/api/v1/public/stats?org_slug=${encodeURIComponent(orgSlug)}` : '/api/v1/public/stats'),
  getPublicReports: (orgSlug?: string) =>
    request<any[]>(orgSlug ? `/api/v1/public/reports?org_slug=${encodeURIComponent(orgSlug)}` : '/api/v1/public/reports'),

  // Intake & Tracking
  previewIntakeAdvisory: (body: {
    category_code: string;
    has_department: boolean;
    has_period: boolean;
    has_attachment: boolean;
    description: string;
  }) =>
    request<{
      advisory_only: boolean;
      completeness_score: number;
      missing_elements: string[];
      urgency_signal: string;
      suggested_category_code: string | null;
    }>('/api/v1/intake/preview-advisory', { method: 'POST', body: JSON.stringify(body) }),
  submitAnonymous: (body: any) =>
    request<{ complaint_id: string; public_number: string; tracking_secret: string; status: string; warning: string }>(
      '/api/v1/intake/anonymous',
      { method: 'POST', body: JSON.stringify(body) }
    ),
  uploadAnonymousAttachment: (public_number: string, tracking_secret: string, file: File) => {
    const fd = new FormData();
    fd.append('public_number', public_number);
    fd.append('tracking_secret', tracking_secret);
    fd.append('file', file);
    return request<{ id: string; filename: string; exif_metadata_stripped: boolean }>('/api/v1/tracking/attachments', {
      method: 'POST',
      body: fd,
    });
  },
  submitIdentified: (body: any) =>
    request<{ complaint_id: string; public_number: string; status: string }>('/api/v1/intake/identified', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  verifyTracking: (public_number: string, tracking_secret: string) =>
    request<any>('/api/v1/tracking/verify', {
      method: 'POST',
      body: JSON.stringify({ public_number, tracking_secret }),
    }),
  sendAnonymousReply: (public_number: string, tracking_secret: string, body: string) =>
    request<any>('/api/v1/tracking/messages', {
      method: 'POST',
      body: JSON.stringify({ public_number, tracking_secret, body }),
    }),

  // Auth & Cabinet
  login: (email: string, password: string) =>
    request<{ mfa_required: boolean; pending_token?: string; dev_totp_code?: string; roles: string[] }>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  verifyMfa: (pending_token: string, code: string) =>
    request<{ verified: boolean }>('/api/v1/auth/mfa/verify', {
      method: 'POST',
      body: JSON.stringify({ pending_token, code }),
    }),
  logout: () => request('/api/v1/auth/logout', { method: 'POST' }),
  getSession: () => request<{ authenticated: boolean; user: UserProfile | null }>('/api/v1/auth/session'),
  getMe: () => request<UserProfile>('/api/v1/me'),
  getMyComplaints: () => request<any[]>('/api/v1/me/complaints'),
  getMyComplaintDetail: (id: string) => request<any>(`/api/v1/me/complaints/${id}`),
  replyMyComplaint: (id: string, body: string) =>
    request<any>(`/api/v1/me/complaints/${id}/messages`, { method: 'POST', body: JSON.stringify({ body }) }),
  uploadMyComplaintAttachment: (id: string, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return request<{ id: string; filename: string; exif_metadata_stripped: boolean }>(`/api/v1/me/complaints/${id}/attachments`, {
      method: 'POST',
      body: fd,
    });
  },
  getMyNotifications: () => request<any[]>('/api/v1/me/notifications'),

  // Cases
  listCases: () => request<any[]>('/api/v1/cases'),
  listAssignees: (complaintId?: string) =>
    request<Array<{ id: string; full_name: string; email: string; department_id: string | null; coi_flag: string | null }>>(
      complaintId ? `/api/v1/cases/assignees?complaint_id=${encodeURIComponent(complaintId)}` : '/api/v1/cases/assignees'
    ),
  getCaseDetail: (id: string) => request<any>(`/api/v1/cases/${id}`),
  revealIdentity: (id: string) => request<any>(`/api/v1/cases/${id}/identity`),
  assignCase: (id: string, body: any) => request<any>(`/api/v1/cases/${id}/assign`, { method: 'POST', body: JSON.stringify(body) }),
  transitionStatus: (id: string, to_status: string, reason: string) =>
    request<any>(`/api/v1/cases/${id}/status`, { method: 'POST', body: JSON.stringify({ to_status, reason }) }),
  addInternalNote: (id: string, body: string) =>
    request<any>(`/api/v1/cases/${id}/notes`, { method: 'POST', body: JSON.stringify({ body }) }),
  sendApplicantMessage: (id: string, body: string) =>
    request<any>(`/api/v1/cases/${id}/messages`, { method: 'POST', body: JSON.stringify({ body }) }),
  uploadAttachment: (caseId: string, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return request<any>(`/api/v1/cases/${caseId}/attachments`, { method: 'POST', body: fd });
  },

  // Risks, Action Plans, Analytics
  listRisks: () => request<any[]>('/api/v1/risks'),
  createRisk: (body: any) => request<any>('/api/v1/risks', { method: 'POST', body: JSON.stringify(body) }),
  listActionPlans: () => request<any[]>('/api/v1/action-plans'),
  updateMeasure: (id: string, status: string, comment?: string) =>
    request<any>(`/api/v1/action-plans/measures/${id}`, { method: 'PATCH', body: JSON.stringify({ status, comment }) }),
  getAnalyticsOverview: () => request<any>('/api/v1/analytics/overview'),

  // Admin
  adminListUsers: () => request<any[]>('/api/v1/admin/users'),
  adminCreateUser: (body: any) => request<any>('/api/v1/admin/users', { method: 'POST', body: JSON.stringify(body) }),
  adminListDepartments: () => request<any[]>('/api/v1/admin/departments'),
  adminCreateDepartment: (body: any) => request<any>('/api/v1/admin/departments', { method: 'POST', body: JSON.stringify(body) }),
  adminListCategories: () => request<any[]>('/api/v1/admin/categories'),
  adminCreateCategory: (body: any) => request<any>('/api/v1/admin/categories', { method: 'POST', body: JSON.stringify(body) }),
  adminGetSettings: () => request<Record<string, any>>('/api/v1/admin/settings'),

  // Auditor
  getAuditLogs: () => request<any[]>('/api/v1/audit/logs'),
  getSecurityEvents: () => request<any[]>('/api/v1/audit/security-events'),
  verifyAuditChain: () => request<{ intact: boolean; checked_entries: number; broken_entry_id: number | null }>('/api/v1/audit/verify-chain'),
};
