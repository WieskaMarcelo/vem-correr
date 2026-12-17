import { Link } from 'react-router';
import { usePageTitle } from '../shared/ui/usePageTitle';

const PILLARS = [
  {
    title: 'Treinador prescreve',
    text: 'O plano da semana sai de um lugar só, sem planilha solta nem mensagem perdida.',
  },
  {
    title: 'Atleta executa e registra',
    text: 'Cada atleta vê o treino do dia e marca o que fez: distância, tempo e esforço.',
  },
  {
    title: 'Planejado contra realizado',
    text: 'Os dois enxergam a evolução e sabem quem treinou, quem faltou e quem precisa de atenção.',
  },
];

export function HomePage() {
  usePageTitle('Início');
  return (
    <>
      <section className="hero" aria-labelledby="hero-titulo">
        <div className="container hero-inner">
          <p className="eyebrow">Para assessorias de corrida</p>
          <h1 id="hero-titulo">Treino prescrito, treino feito, evolução à vista.</h1>
          <p className="lead">
            O Vem Correr reúne a operação da sua assessoria em um único lugar: treinadores, atletas
            e os dados de cada um, com acesso controlado e em conformidade com a LGPD.
          </p>
          <div className="hero-actions">
            <Link to="/cadastro" className="button button-primary">
              Criar conta
            </Link>
            <Link to="/entrar" className="button button-secondary">
              Já tenho conta
            </Link>
          </div>
        </div>
      </section>
      <section className="container pillars" aria-labelledby="pilares-titulo">
        <h2 id="pilares-titulo">Como funciona</h2>
        <ol className="pillar-list">
          {PILLARS.map((pillar) => (
            <li key={pillar.title} className="pillar">
              <h3>{pillar.title}</h3>
              <p>{pillar.text}</p>
            </li>
          ))}
        </ol>
        <p className="note">
          Em construção: hoje já funcionam o cadastro, a confirmação de e-mail e o login. As
          organizações, os atletas e os treinos chegam nas próximas fases.
        </p>
      </section>
    </>
  );
}
