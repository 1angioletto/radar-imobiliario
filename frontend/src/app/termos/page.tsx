import type { Metadata } from "next";
import Link from "next/link";
import PaginaLegal from "@/components/vendas/PaginaLegal";
import { CONTATO_URL, EMPRESA, RESPONSAVEL } from "@/lib/empresa";

export const metadata: Metadata = { title: "Termos de uso · Radar Imobiliário" };

export default function Termos() {
  return (
    <PaginaLegal titulo="Termos de uso">
      <p>
        Estes Termos regem o uso do {EMPRESA.marca} (o &quot;Radar&quot;), serviço oferecido por {RESPONSAVEL} (&quot;nós&quot;). Ao criar uma conta ou contratar um plano, você concorda com estes Termos e com
        a nossa <Link href="/privacidade">Política de privacidade</Link>.
      </p>

      <h2>1. O que é o Radar</h2>
      <p>
        O Radar reúne anúncios imobiliários publicados em portais públicos e os compara com o preço normal da região
        (preço por m² do bairro ou da cidade), mostrando oportunidades, estimativas de rentabilidade e indicadores por
        bairro. Cada imóvel traz o link para o anúncio original.
      </p>

      <h2>2. Informação, não recomendação</h2>
      <ul>
        <li>
          Os dados vêm de anúncios de terceiros e podem estar desatualizados, incompletos ou errados. Não garantimos
          que o imóvel ainda esteja disponível nem que o preço, a área ou as características estejam corretos.
        </li>
        <li>
          Scores, medianas, rentabilidade estimada e o termômetro de bairros são <strong>cálculos estatísticos</strong>,
          não avaliação de imóvel, laudo, consultoria jurídica ou recomendação de investimento.
        </li>
        <li>
          Antes de fechar qualquer negócio, visite o imóvel, confira a documentação e, se precisar, procure um
          corretor, advogado ou avaliador. A decisão é sempre sua.
        </li>
      </ul>

      <h2>3. Conta</h2>
      <ul>
        <li>Você precisa ter 18 anos ou mais e informar um e-mail válido.</li>
        <li>A conta é pessoal: não compartilhe sua senha. Você responde pelo que for feito com ela.</li>
        <li>
          No cadastro você informa seu perfil (pessoa que procura imóvel, imobiliária, corretor ou investidor), que
          define o teste grátis e as comunicações que você recebe.
        </li>
      </ul>

      <h2>4. Teste grátis</h2>
      <p>
        Novas contas têm 7 dias grátis, sem cartão e sem cobrança automática ao final. Os módulos liberados no teste
        dependem do perfil escolhido. Terminado o teste, o acesso aos dados depende de um plano pago.
      </p>

      <h2>5. Planos, preços e pagamento</h2>
      <ul>
        <li>
          O preço depende dos módulos (Aluguel e/ou Venda), do número de cidades e, para profissionais, do número de
          usuários. O valor final aparece antes do pagamento e é o que vale para a contratação.
        </li>
        <li>
          Os pagamentos (Pix, boleto ou cartão) são processados pelo <strong>Asaas</strong>, instituição de pagamento
          parceira. Não recebemos nem guardamos dados do seu cartão.
        </li>
        <li>
          <strong>Assinatura mensal:</strong> renova automaticamente a cada mês até ser cancelada. Cada pagamento libera
          31 dias de acesso. <strong>Pagamento avulso:</strong> libera o período informado na compra, sem renovação.
        </li>
        <li>O acesso é liberado depois que o Asaas confirma o pagamento (boleto pode levar até 3 dias úteis).</li>
        <li>
          Podemos mudar os preços. A mudança não afeta o período já pago; para assinaturas, avisamos com antecedência
          antes da próxima cobrança.
        </li>
      </ul>

      <h2>6. Cancelamento e reembolso</h2>
      <ul>
        <li>
          Você pode cancelar a renovação da assinatura a qualquer momento em <strong>Meu plano</strong>. O acesso
          continua até o fim do período já pago e não há novas cobranças.
        </li>
        <li>
          <strong>Direito de arrependimento:</strong> como a contratação é pela internet, você pode desistir em até 7
          dias depois do pagamento e receber o valor de volta integralmente (art. 49 do Código de Defesa do
          Consumidor). Basta pedir pelo e-mail <a href={CONTATO_URL}>{EMPRESA.email}</a>.
        </li>
        <li>Fora desse prazo, não há reembolso proporcional de período já iniciado.</li>
      </ul>

      <h2>7. Contas de equipe (imobiliárias)</h2>
      <p>
        No plano com mais de um usuário, quem contrata (o titular) convida os membros da equipe pelo e-mail. Os
        membros usam o plano do titular e perdem o acesso se o plano vencer, for cancelado ou se forem removidos da
        equipe. O titular é responsável pelo uso feito pela equipe e por ter autorização para informar o e-mail de
        cada membro.
      </p>

      <h2>8. Uso permitido</h2>
      <p>Você pode usar o Radar para as suas próprias decisões e para o seu trabalho. Não é permitido:</p>
      <ul>
        <li>copiar, extrair em massa, revender ou redistribuir os dados ou o conteúdo do Radar;</li>
        <li>usar robôs, scripts ou qualquer automação para acessar o site ou a API;</li>
        <li>compartilhar o acesso com pessoas que não são da sua conta ou equipe;</li>
        <li>usar os dados de contato de anunciantes para envio de mensagens em massa (spam);</li>
        <li>tentar burlar limites do plano, a segurança ou o funcionamento do serviço.</li>
      </ul>
      <p>Se isso acontecer, podemos suspender ou encerrar a conta, sem reembolso do período em curso.</p>

      <h2>9. Disponibilidade</h2>
      <p>
        Trabalhamos para manter o Radar no ar e os dados atualizados todos os dias, mas o serviço depende dos portais
        de origem e de fornecedores de tecnologia. Pode haver interrupções, atrasos na coleta ou cidades com
        cobertura parcial. As cidades atendidas e as funcionalidades podem mudar com o tempo.
      </p>

      <h2>10. Responsabilidade</h2>
      <p>
        Não somos parte de nenhuma negociação de imóvel e não respondemos por anúncios, preços, imóveis ou condutas de
        anunciantes, imobiliárias ou portais. Na máxima extensão permitida pela lei, nossa responsabilidade se limita
        ao valor pago por você nos últimos 12 meses. Nada aqui limita os seus direitos como consumidor.
      </p>

      <h2>11. Propriedade intelectual</h2>
      <p>
        A marca, o site, os cálculos e a organização dos dados são nossos. Os anúncios, fotos e textos pertencem aos
        seus autores; mostramos trechos com o link para o anúncio original. Se você é anunciante e quer a remoção de
        um anúncio, escreva para <a href={CONTATO_URL}>{EMPRESA.email}</a>.
      </p>

      <h2>12. Mudanças nestes Termos</h2>
      <p>
        Podemos atualizar estes Termos. Mudanças relevantes são avisadas no site ou por e-mail antes de valer. Ao
        continuar usando o Radar depois disso, você concorda com a nova versão.
      </p>

      <h2>13. Contato e foro</h2>
      <p>
        Dúvidas, pedidos e reclamações: <a href={CONTATO_URL}>{EMPRESA.email}</a>. Estes Termos seguem as leis do Brasil.
        Fica eleito o foro da comarca de {EMPRESA.cidadeUf}, ressalvado o direito do consumidor de propor ação no
        foro do seu domicílio.
      </p>
    </PaginaLegal>
  );
}
