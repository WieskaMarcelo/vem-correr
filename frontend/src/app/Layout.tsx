import { Link, NavLink, Outlet } from 'react-router';
import { useSession } from '../features/identity/session';

export function Layout() {
  const { session } = useSession();
  const authenticated = session.status === 'authenticated';

  return (
    <>
      <a className="skip-link" href="#conteudo">
        Pular para o conteúdo
      </a>
      <header className="site-header">
        <div className="container header-inner">
          <Link to="/" className="brand">
            <span className="brand-mark" aria-hidden="true">
              VC
            </span>
            <span className="brand-name">Vem Correr</span>
          </Link>
          <nav aria-label="Principal">
            <ul className="nav-list">
              {authenticated ? (
                <>
                  <li>
                    <NavLink to="/organizacoes">Organizações</NavLink>
                  </li>
                  <li>
                    <NavLink to="/conta">Minha conta</NavLink>
                  </li>
                </>
              ) : (
                <>
                  <li>
                    <NavLink to="/entrar">Entrar</NavLink>
                  </li>
                  <li>
                    <NavLink to="/cadastro" className="nav-cta">
                      Criar conta
                    </NavLink>
                  </li>
                </>
              )}
            </ul>
          </nav>
        </div>
      </header>
      <main id="conteudo" tabIndex={-1}>
        <Outlet />
      </main>
      <footer className="site-footer">
        <div className="container">
          <p>Vem Correr · versão de desenvolvimento</p>
        </div>
      </footer>
    </>
  );
}
