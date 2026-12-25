import { Navigate, createBrowserRouter } from 'react-router-dom';
import MainLayout from '@/app/layouts/MainLayout';
import ProtectedLayout from '@/app/layouts/ProtectedLayout';
import LoginPage from '@/features/auth/LoginPage';
import { DashboardPage } from '@/features/dashboard';
import { LiveMonitorPage } from '@/features/live-monitor';
import { ThreatDetectionPage } from '@/features/threat-detection';
import { ContextAnalysisPage } from '@/features/context-analysis';
import { PolicyEnforcementPage } from '@/features/policy-enforcement';
import { ToolSecurityPage } from '@/features/tool-security';
import { ApprovalsPage } from '@/features/approvals';
import { RiskAnalyticsPage } from '@/features/risk-analytics';
import { InvestigationsPage } from '@/features/investigations';
import { AuditLogsPage } from '@/features/audit-logs';
import { ApplicationsPage } from '@/features/applications';
import { IntegrationsPage } from '@/features/integrations';

export const router = createBrowserRouter([
  { path: '/login', element: <LoginPage /> },
  {
    path: '/',
    element: <ProtectedLayout />,
    children: [
      {
        element: <MainLayout />,
        children: [
          { index: true, element: <Navigate to="/dashboard" replace /> },
          { path: 'dashboard', element: <DashboardPage /> },
          { path: 'live-monitor', element: <LiveMonitorPage /> },
          { path: 'threat-detection', element: <ThreatDetectionPage /> },
          { path: 'context-analysis', element: <ContextAnalysisPage /> },
          { path: 'policy-enforcement', element: <PolicyEnforcementPage /> },
          { path: 'tool-security', element: <ToolSecurityPage /> },
          { path: 'approvals', element: <ApprovalsPage /> },
          { path: 'risk-analytics', element: <RiskAnalyticsPage /> },
          { path: 'investigations', element: <InvestigationsPage /> },
          { path: 'audit-logs', element: <AuditLogsPage /> },
          { path: 'applications', element: <ApplicationsPage /> },
          { path: 'integrations', element: <IntegrationsPage /> },
          { path: '*', element: <div className="p-6 text-slate-400">Not found.</div> },
        ],
      },
    ],
  },
]);