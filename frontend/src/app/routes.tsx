import type { RouteObject } from 'react-router';
import { AccountPage } from '../features/identity/pages/AccountPage';
import { ConfirmEmailPage } from '../features/identity/pages/ConfirmEmailPage';
import { ForgotPasswordPage } from '../features/identity/pages/ForgotPasswordPage';
import { LoginPage } from '../features/identity/pages/LoginPage';
import { RegisterPage } from '../features/identity/pages/RegisterPage';
import { ResetPasswordPage } from '../features/identity/pages/ResetPasswordPage';
import { AcceptInvitationPage } from '../features/organizations/AcceptInvitationPage';
import { InvitationsPage } from '../features/organizations/InvitationsPage';
import { AuditPage } from '../features/organizations/AuditPage';
import { MembersPage } from '../features/organizations/MembersPage';
import { OrganizationsPage } from '../features/organizations/OrganizationsPage';
import { HomePage } from '../pages/HomePage';
import { NotFoundPage } from '../pages/NotFoundPage';
import { Layout } from './Layout';
import { RequireSession } from './RequireSession';

// Caminhos em português: são a "cara" do produto para o usuário.
// /confirmar-email é o destino do link do e-mail (backend: FileOutboxEmailSender).
export const routes: RouteObject[] = [
  {
    element: <Layout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'cadastro', element: <RegisterPage /> },
      { path: 'confirmar-email', element: <ConfirmEmailPage /> },
      { path: 'entrar', element: <LoginPage /> },
      { path: 'esqueci-senha', element: <ForgotPasswordPage /> },
      // Destino do link de redefinição enviado por e-mail (RF-03).
      { path: 'redefinir-senha', element: <ResetPasswordPage /> },
      {
        path: 'conta',
        element: (
          <RequireSession>
            <AccountPage />
          </RequireSession>
        ),
      },
      {
        path: 'organizacoes',
        element: (
          <RequireSession>
            <OrganizationsPage />
          </RequireSession>
        ),
      },
      {
        path: 'convites',
        element: (
          <RequireSession>
            <InvitationsPage />
          </RequireSession>
        ),
      },
      {
        path: 'membros',
        element: (
          <RequireSession>
            <MembersPage />
          </RequireSession>
        ),
      },
      {
        path: 'auditoria',
        element: (
          <RequireSession>
            <AuditPage />
          </RequireSession>
        ),
      },
      // Destino do link do convite enviado por e-mail (RF-08). Trata a falta de sessão.
      { path: 'convite', element: <AcceptInvitationPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
];
