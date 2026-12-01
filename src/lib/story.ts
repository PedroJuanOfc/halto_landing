// The build story (/bastidores). Every number and time comes from the formwise repo's git
// history on 2026-11-30 (develop: 300 commits, merges included); refresh them when updating.

import type { Lang } from "./content";

type Story = {
  meta: { title: string; description: string };
  kicker: string;
  title: string;
  lede: string;
  stats: { value: string; label: string }[];
  timelineTitle: string;
  timeline: { day: string; time: string; title: string; body: string }[];
  decisionsTitle: string;
  decisions: { title: string; body: string }[];
  beforeAfter: { title: string; body: string; before: string; after: string };
  howTitle: string;
  how: string[];
  cta: string;
};

const pt: Story = {
  meta: {
    title: "Bastidores do Halto: um app de treino em dois dias",
    description:
      "Como o Halto foi feito: 300 commits em dois dias, as decisões que mudaram o produto e o teste cego de voz.",
  },
  kicker: "Bastidores",
  title: "Dois dias, 300 commits.",
  lede: "O Halto começou como solução para um problema meu: registrar o treino sem parar para digitar. A ideia vinha comigo fazia um tempo. Quando decidi tirar do papel e abrir para mais gente, ela virou, em dois dias, um app no iPhone com servidor, voz, recordes e um teste cego de voz. Esta é a linha do tempo, tirada do histórico do repositório.",
  stats: [
    { value: "300", label: "commits entre 29 e 30 de novembro" },
    { value: "433", label: "testes automáticos (347 no servidor, 86 no app)" },
    { value: "40", label: "tarefas escritas antes de virar código" },
    { value: "~22 mil", label: "linhas de Python e Swift" },
  ],
  timelineTitle: "Linha do tempo",
  timeline: [
    {
      day: "Antes",
      time: "",
      title: "O problema",
      body: "Eu queria registrar o treino sem digitar tudo à mão no meio da série. A ideia de falar a série ficou comigo por um tempo antes de virar código.",
    },
    { day: "29 nov", time: "00:02", title: "Primeiro commit", body: "O plano escrito: o que entra, o que fica para depois e por quê." },
    {
      day: "29 nov",
      time: "01:42",
      title: "O Whisper local durou 25 minutos",
      body: "Rodar a transcrição no próprio servidor era de graça, mas errava os números falados. Num app que só registra números, isso não serve. Ficou a transcrição da OpenAI.",
    },
    {
      day: "29 nov",
      time: "02:41",
      title: "Primeiro app no iPhone",
      body: "Só leitura. O registro ainda era por um bot no Telegram: você mandava um áudio, o bot anotava.",
    },
    {
      day: "29 nov",
      time: "03:29",
      title: "Recordes e conquistas",
      body: "Recorde por exercício, 20 conquistas, peso corporal, correções por voz e um catálogo de 251 exercícios.",
    },
    {
      day: "29 nov",
      time: "11:49",
      title: "Três caras para o app",
      body: "Caderno de papel, anilha ou linha do tempo de voz. Ganhou a anilha: sempre escuro, letra de placar e o desenho da carga em cada exercício.",
    },
    {
      day: "29 nov",
      time: "15:22",
      title: "Redesign com prints reais",
      body: "Três revisões em paralelo (visual, acessibilidade e usabilidade) sobre prints do app rodando. Quatro fases de mudança no mesmo dia.",
    },
    { day: "29 nov", time: "16:18", title: "Formwise vira Halto", body: "Nome novo, símbolo novo: duas anilhas e uma onda de voz no lugar da barra." },
    {
      day: "29 nov",
      time: "22:53",
      title: "Adeus, Telegram",
      body: "O bot sai. Registrar passa a ser no app: segurar o botão e falar. Entrar por e-mail, exportar e excluir a conta entram no mesmo dia.",
    },
    {
      day: "30 nov",
      time: "16:24",
      title: "Primeiro minuto",
      body: "Seis rotinas prontas e um tour guiado, para quem abre o app sem saber o que treinar.",
    },
    {
      day: "30 nov",
      time: "19:09",
      title: "Teste cego de voz",
      body: "80 gravações feitas no próprio app, com casos como música alta, fôlego curto, libras e inglês. 56 para ajustar, 24 guardadas para a nota final: 24 de 24.",
    },
    { day: "30 nov", time: "20:14", title: "usehalto.com no ar", body: "Este site, servido do mesmo servidor do app." },
  ],
  decisionsTitle: "Decisões que mudaram o produto",
  decisions: [
    {
      title: "Medir a voz em vez de achar",
      body: "Gravar 80 frases e separar 24 que o sistema nunca viu foi o único jeito de saber se a voz funciona fora da minha cabeça. A nota saiu do teste, não de impressão.",
    },
    {
      title: "Tirar o Telegram",
      body: "O bot foi rápido de fazer e provou a ideia. Quando o app passou a registrar por voz sozinho, parei de usar o bot, e ele saiu.",
    },
    {
      title: "Um desenho em vez de uma tabela",
      body: "Ver as anilhas na barra responde a pergunta de antes da série: o que eu coloco aqui? A tabela só dizia o número.",
    },
  ],
  beforeAfter: {
    title: "Antes e depois",
    body: "A aba Treinar no começo do dia 29 e depois do redesign: o próximo treino em destaque, com o levantamento mais pesado desenhado na barra.",
    before: "Antes: cinco cartões iguais.",
    after: "Depois: o próximo treino primeiro.",
  },
  howTitle: "Como foi feito",
  how: [
    "Uma pessoa, com o Claude Code (a IA da Anthropic) escrevendo código junto. Eu decidia o produto, revisava cada mudança e testava no meu iPhone.",
    "Servidor em Python (FastAPI e Postgres) num VPS próprio, app em SwiftUI, voz pela OpenAI. Cada mudança num branch, com testes antes de entrar.",
    "Sem planilha de métricas antes de construir: o que travava o registro do treino passava na frente de qualquer funcionalidade nova.",
  ],
  cta: "Entrar na lista de espera",
};

const en: Story = {
  meta: {
    title: "Behind Halto: a workout app in two days",
    description:
      "How Halto was built: 300 commits in two days, the decisions that changed the product and the blind voice test.",
  },
  kicker: "Behind the build",
  title: "Two days, 300 commits.",
  lede: "Halto started as a fix for a problem of mine: logging workouts without stopping to type. The idea had been with me for a while. When I decided to build it and open it to more people, it became, in two days, an iPhone app with a server, voice logging, records and a blind voice test. This is the timeline, taken from the repository's history.",
  stats: [
    { value: "300", label: "commits on November 29 and 30" },
    { value: "433", label: "automated tests (347 on the server, 86 in the app)" },
    { value: "40", label: "tasks written down before they became code" },
    { value: "~22k", label: "lines of Python and Swift" },
  ],
  timelineTitle: "Timeline",
  timeline: [
    {
      day: "Before",
      time: "",
      title: "The problem",
      body: "I wanted to log my workouts without typing everything by hand mid-set. The idea of saying the set stayed with me for a while before it became code.",
    },
    { day: "Nov 29", time: "00:02", title: "First commit", body: "The written plan: what's in, what waits, and why." },
    {
      day: "Nov 29",
      time: "01:42",
      title: "Local Whisper lasted 25 minutes",
      body: "Running transcription on our own server was free, but it got spoken numbers wrong. In an app that only logs numbers, that's no good. OpenAI's transcription stayed.",
    },
    {
      day: "Nov 29",
      time: "02:41",
      title: "First iPhone app",
      body: "Read-only. Logging still went through a Telegram bot: you sent a voice note, the bot wrote it down.",
    },
    {
      day: "Nov 29",
      time: "03:29",
      title: "Records and achievements",
      body: "Records per exercise, 20 achievements, body weight, voice corrections and a catalog of 251 exercises.",
    },
    {
      day: "Nov 29",
      time: "11:49",
      title: "Three faces for the app",
      body: "Paper logbook, weight plate or voice timeline. The plate won: always dark, scoreboard type and a drawing of the load on every exercise.",
    },
    {
      day: "Nov 29",
      time: "15:22",
      title: "Redesign from real screenshots",
      body: "Three reviews in parallel (visual, accessibility and usability) on screenshots of the running app. Four rounds of changes the same day.",
    },
    { day: "Nov 29", time: "16:18", title: "Formwise becomes Halto", body: "New name, new mark: two plates with a voice wave for a bar." },
    {
      day: "Nov 29",
      time: "22:53",
      title: "Goodbye, Telegram",
      body: "The bot goes. Logging moves into the app: hold the button and talk. Email sign-in, data export and account deletion land the same day.",
    },
    {
      day: "Nov 30",
      time: "16:24",
      title: "The first minute",
      body: "Six ready-made routines and a guided tour, for people who open the app not knowing what to train.",
    },
    {
      day: "Nov 30",
      time: "19:09",
      title: "Blind voice test",
      body: "80 recordings made in the app itself, with cases like loud music, short breath, pounds and English. 56 for tuning, 24 kept for the final score: 24 of 24.",
    },
    { day: "Nov 30", time: "20:14", title: "usehalto.com goes live", body: "This site, served from the same server as the app." },
  ],
  decisionsTitle: "Decisions that changed the product",
  decisions: [
    {
      title: "Measure the voice instead of guessing",
      body: "Recording 80 sentences and setting aside 24 the system never saw was the only way to know voice logging works outside my head. The score came from the test, not from a feeling.",
    },
    {
      title: "Drop Telegram",
      body: "The bot was quick to build and proved the idea. Once the app could log by voice on its own, I stopped using the bot, and it went.",
    },
    {
      title: "A drawing instead of a table",
      body: "Seeing the plates on the bar answers the question before a set: what do I load? The table only gave the number.",
    },
  ],
  beforeAfter: {
    title: "Before and after",
    body: "The Train tab early on the 29th and after the redesign: the next workout up top, with the heaviest lift drawn on the bar.",
    before: "Before: five identical cards.",
    after: "After: the next workout first.",
  },
  howTitle: "How it was made",
  how: [
    "One person, with Claude Code (Anthropic's AI) writing code alongside. I decided the product, reviewed every change and tested it on my iPhone.",
    "A Python server (FastAPI and Postgres) on our own VPS, a SwiftUI app, voice through OpenAI. Every change on a branch, with tests before it lands.",
    "No metrics spreadsheet before building: whatever got in the way of logging a workout jumped ahead of any new feature.",
  ],
  cta: "Join the waitlist",
};

export const story: Record<Lang, Story> = { pt, en };
