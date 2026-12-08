import type { Metadata } from "next";
import Link from "next/link";
import PaginaLegal from "@/components/vendas/PaginaLegal";
import { CONTATO_URL, EMPRESA, RESPONSAVEL } from "@/lib/empresa";

export const metadata: Metadata = { title: "Política de privacidade · Radar Imobiliário" };

export default function Privacidade() {
  return (
    <PaginaLegal titulo="Política de privacidade">
      <p>
        Esta Política explica quais dados pessoais o {EMPRESA.marca} trata, para quê e quais são os seus direitos, de
        acordo com a Lei Geral de Proteção de Dados (LGPD, Lei 13.709/2018). O controlador dos dados é {RESPONSAVEL}. Veja também os <Link href="/termos">Termos de uso</Link>.
      </p>

      <h2>1. Dados que tratamos</h2>
      <ul>
        <li>
          <strong>Cadastro:</strong> e-mail, senha (guardada de forma criptografada pelo serviço de login, nós não temos
          acesso a ela) e o perfil escolhido (pessoa, imobiliária, corretor ou investidor).
        </li>
        <li>
          <strong>Plano e pagamento:</strong> nome ou razão social, CPF ou CNPJ, plano contratado, valores, datas e
          situação dos pagamentos. Os dados de cartão são digitados direto na página do Asaas e não passam por nós.
        </li>
        <li>
          <strong>Equipe:</strong> e-mails dos membros convidados pelo titular de um plano de equipe.
        </li>
        <li>
          <strong>Uso:</strong> data do último acesso e registros técnicos (endereço IP, navegador, horário e erros),
          necessários para segurança e para manter o serviço funcionando.
        </li>
        <li>
          <strong>Origem do cadastro:</strong> se você chegou por um link de campanha (por exemplo, um anúncio), guardamos
          de onde veio (rede, campanha e página de entrada) para saber quais divulgações funcionam.
        </li>
        <li>
          <strong>Anúncios de imóveis:</strong> os anúncios exibidos vêm de portais públicos e podem conter o nome do
          anunciante (normalmente uma imobiliária ou corretor). Mostramos esses dados como estão no anúncio, com o link
          para a fonte.
        </li>
      </ul>

      <h2>2. Para que usamos</h2>
      <ul>
        <li>Criar e manter sua conta, fazer login e liberar o acesso conforme o seu plano (execução de contrato).</li>
        <li>Cobrar, emitir a cobrança e cumprir obrigações fiscais e contábeis (contrato e obrigação legal).</li>
        <li>Prevenir fraudes e abusos e proteger o serviço (legítimo interesse).</li>
        <li>Responder aos seus pedidos de suporte (contrato e legítimo interesse).</li>
        <li>
          Enviar novidades, ofertas e conteúdos de acordo com o seu perfil (legítimo interesse). Você pode parar de
          receber a qualquer momento pelo link de descadastro ou pelo nosso e-mail.
        </li>
        <li>Melhorar o produto com estatísticas agregadas de uso.</li>
      </ul>
      <p>Não vendemos seus dados pessoais.</p>

      <h2>3. Com quem compartilhamos</h2>
      <ul>
        <li>
          <strong>Google Cloud / Firebase:</strong> hospedagem do site, banco de dados e login. Os servidores ficam nos
          Estados Unidos; a transferência internacional segue as garantias previstas na LGPD (art. 33), com cláusulas
          contratuais do fornecedor.
        </li>
        <li>
          <strong>Asaas:</strong> processamento dos pagamentos (nome, CPF/CNPJ, e-mail e valores).
        </li>
        <li>
          <strong>Titular da equipe:</strong> se você entrou por convite de uma imobiliária, o titular vê o seu e-mail na
          lista da equipe.
        </li>
        <li>Autoridades públicas, quando a lei ou uma ordem judicial exigir.</li>
      </ul>

      <h2>4. Cookies e armazenamento no navegador</h2>
      <p>
        Usamos o armazenamento necessário para manter você conectado e lembrar preferências, como o tema claro ou
        escuro, além da origem do link de campanha pelo qual você chegou e do identificador do clique no anúncio, quando
        houver. Esses dados ficam no seu navegador e só seguem para a Meta nas condições do parágrafo abaixo.
      </p>
      <p>
        <strong>Cookies de medição (opcionais):</strong> só se você aceitar no aviso de cookies, usamos o Meta Pixel
        (Meta Platforms) e o Google Analytics (Google) para saber quantas pessoas visitam o site, de quais anúncios
        vieram, quantas pediram a lista completa e quantas criaram conta. Esses serviços recebem dados de navegação, como páginas vistas, endereço IP,
        navegador e o identificador da conta criada, e podem tratá-los fora do Brasil. Nesse caso, quando você cria
        a conta, também avisamos a Meta a partir do nosso servidor (API de Conversões), com o seu e-mail e o
        identificador da conta em formato codificado (hash), o endereço IP, o navegador e os cookies da Meta, para
        medir e melhorar a entrega dos nossos anúncios. Se você recusar, nada disso é carregado nem enviado, e o site
        funciona igual. Para mudar de ideia, apague os dados do site no seu navegador: o aviso
        aparece de novo.
      </p>

      <h2>5. Por quanto tempo guardamos</h2>
      <ul>
        <li>Dados da conta: enquanto a conta existir. Se você pedir a exclusão, apagamos em até 30 dias.</li>
        <li>
          Dados de pagamento: pelo prazo exigido pela legislação fiscal e para defesa em eventuais processos (em geral,
          5 anos), mesmo depois da exclusão da conta.
        </li>
        <li>Registros de acesso: pelo menos 6 meses, como exige o Marco Civil da Internet.</li>
      </ul>

      <h2>6. Seus direitos</h2>
      <p>Você pode, a qualquer momento, pedir:</p>
      <ul>
        <li>confirmação de que tratamos seus dados e acesso a eles;</li>
        <li>correção de dados incompletos ou errados;</li>
        <li>exclusão da conta e dos dados (exceto o que a lei obriga a guardar);</li>
        <li>portabilidade, informação sobre com quem compartilhamos e revisão de decisões automatizadas;</li>
        <li>oposição ao envio de comunicações de marketing.</li>
      </ul>
      <p>
        Peça pelo e-mail <a href={CONTATO_URL}>{EMPRESA.email}</a>. Respondemos em até 15 dias. Você também pode
        reclamar à Autoridade Nacional de Proteção de Dados (ANPD).
      </p>

      <h2>7. Segurança</h2>
      <p>
        Usamos conexão criptografada (HTTPS), controle de acesso por plano verificado no servidor e fornecedores com
        certificações de segurança. Nenhum sistema é 100% seguro; se houver um incidente que possa trazer risco a
        você, avisaremos você e a ANPD.
      </p>

      <h2>8. Encarregado de dados (DPO) e mudanças</h2>
      <p>
        O contato do encarregado pelo tratamento de dados pessoais é <a href={CONTATO_URL}>{EMPRESA.email}</a>.
        Podemos atualizar esta Política; a data no topo mostra a versão em vigor, e mudanças relevantes são avisadas
        no site ou por e-mail.
      </p>
    </PaginaLegal>
  );
}
