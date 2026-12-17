import { Link } from 'react-router';
import { usePageTitle } from '../shared/ui/usePageTitle';

export function NotFoundPage() {
  usePageTitle('Página não encontrada');
  return (
    <div className="container page narrow">
      <h1>Página não encontrada</h1>
      <p>O endereço pode ter sido digitado errado ou a página não existe mais.</p>
      <Link to="/">Voltar para o início</Link>
    </div>
  );
}
