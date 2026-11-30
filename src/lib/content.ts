// Page copy, Portuguese first. Every claim here has to be true of the app today; see
// formwise/docs/tasks/40-landing-page.md for where each number comes from.

export type Lang = "pt" | "en";

export type Utterance = {
  /** What the person says, word by word. `num` words turn into the logged numbers. */
  words: { text: string; num?: "load" | "reps" }[];
  exercise: string;
  load: number;
  reps: number;
  /** The app's suggestion for today ("HOJE"), shown before the set is said. */
  target: { load: number; reps: number };
  /** The app's "last time" line under the target. */
  lastTime: string;
  /** Shown as the app's record toast when this set beats the best. */
  record?: string;
};

const pt = {
  lang: "pt-BR",
  locale: "pt-BR",
  path: "/",
  meta: {
    title: "Halto: registre seu treino falando",
    description:
      "Segure o botão, diga o exercício, a carga e as repetições, e o Halto anota a série. Lista de espera aberta: quem entra ganha 1 mês grátis.",
  },
  nav: { story: "Bastidores", join: "Entrar na lista", skip: "Pular para o conteúdo", home: "Halto, início" },
  hero: {
    title: ["Segura,", "fala,", "pronto."],
    lede: "Registre cada série do treino falando. Você segura o botão, diz o exercício, a carga e as repetições, e o Halto anota.",
    note: "iPhone primeiro, Android depois. Quem entra na lista ganha 1 mês grátis.",
    hold: "Segure para registrar",
    listening: "Ouvindo…",
    workout: "Treino A",
    edit: "Terminar",
    today: "Hoje",
    rest: "descanso",
    undo: "Desfazer",
    scheme: "4 séries · 8–12 reps",
    perSide: "de cada lado",
    bar: "barra de 20 kg",
    utterances: [
      {
        words: [{ text: "supino" }, { text: "reto," }, { text: "sessenta quilos,", num: "load" }, { text: "dez repetições", num: "reps" }],
        exercise: "Supino reto com barra",
        load: 60,
        reps: 10,
        target: { load: 57.5, reps: 10 },
        lastTime: "Última vez: 57,5 kg × 10 · 57,5 kg × 9 · 55 kg × 10",
        record: "Recorde em Supino reto com barra: 60 kg",
      },
      {
        words: [{ text: "agachamento," }, { text: "oitenta e cinco,", num: "load" }, { text: "oito", num: "reps" }],
        exercise: "Agachamento livre",
        load: 85,
        reps: 8,
        target: { load: 85, reps: 8 },
        lastTime: "Última vez: 82,5 kg × 8 · 82,5 kg × 8 · 80 kg × 9",
      },
      {
        words: [{ text: "mesma" }, { text: "coisa," }, { text: "só" }, { text: "que" }, { text: "nove", num: "reps" }],
        exercise: "Agachamento livre",
        load: 85,
        reps: 9,
        target: { load: 85, reps: 8 },
        lastTime: "Última vez: 82,5 kg × 8 · 82,5 kg × 8 · 80 kg × 9",
      },
    ] as Utterance[],
  },
  taps: {
    title: "Uma série, dois jeitos.",
    typing: "Digitando",
    talking: "Falando",
    typingSteps: [
      "Abrir o exercício",
      "Tocar em “adicionar série”",
      "Tocar no campo da carga",
      "Digitar 6 e 0",
      "Tocar no campo das repetições",
      "Digitar 1 e 0",
      "Salvar",
    ],
    typingTaps: [1, 1, 1, 2, 1, 2, 1],
    talkingSteps: ["Segurar o botão e falar"],
    tapsUnit: (n: number): string => (n === 1 ? "toque" : "toques"),
    body: "Registrar 60 kg × 10 digitando leva uns nove toques, com a mão suada e o descanso correndo. Falando, é um toque e o tempo de dizer a frase. Se faltar alguma coisa, a série fica como rascunho para você completar.",
  },
  equipment: {
    title: "O app desenha o que você levantou.",
    body: "Cada exercício abre com o desenho da sua série mais pesada: as anilhas na barra, os halteres, o pino na máquina. Você sabe o que pôr na barra sem fazer conta de anilha.",
    stages: [
      { kind: "barbell", total: 85, caption: "25 + 5 + 2,5 de cada lado · barra de 20 kg" },
      { kind: "dumbbells", total: 14, caption: "14 kg em cada mão" },
      { kind: "machine", total: 7, caption: "Pino na placa 7" },
      { kind: "pullUp", total: 10, caption: "Peso do corpo + 10 kg" },
    ],
    units: { barbell: "kg", dumbbells: "kg", machine: "placa", pullUp: "kg extra" },
  },
  proof: {
    title: "Seus números sem planilha.",
    body: "Recordes, a semana contra a anterior, o calendário do mês e quantas séries cada músculo levou. Tudo sai das séries que você falou.",
    screens: [
      { file: "fim-recorde", caption: "Fim do treino: o recorde carregado na barra e o total contra a última vez." },
      { file: "historico-resumo", caption: "Semanas seguidas, esta semana contra a passada e o mês no calendário." },
      { file: "exercicio-progresso", caption: "Cada exercício com o recorde e a série mais pesada de cada treino." },
      { file: "conquistas", caption: "Conquistas desenhadas como anilhas." },
    ],
    voiceNumber: "24 de 24",
    voiceTitle: "no teste cego de voz.",
    voiceBody:
      "Gravamos 80 frases de verdade: com música alta, ofegante, em quilos e em libras, até em inglês. 56 serviram para ajustar o Halto e 24 ficaram guardadas para a prova final, frases que ele nunca tinha ouvido. Acertou todas. Contando as 80, foram 78.",
  },
  routines: {
    title: "Não sabe o que treinar hoje?",
    body: "Comece por uma das rotinas prontas e mude o que quiser depois. O Halto lembra qual é o próximo treino.",
    perWeek: (n: number) => `${n}× por semana`,
    items: [
      { name: "Full Body", summary: "Corpo todo em cada treino, alternando A e B. Bom para começar.", days: 3 },
      { name: "Superior/Inferior", summary: "Parte de cima num dia, pernas no outro.", days: 4 },
      { name: "ABC", summary: "Peito e tríceps, costas e bíceps, pernas e ombros.", days: 3 },
      { name: "Push/Pull/Legs", summary: "Empurrar, puxar e pernas, para quem já treina.", days: 6 },
      { name: "Só máquinas", summary: "Tudo em máquinas, sem barra nem halter.", days: 3 },
      { name: "Em casa com halteres", summary: "Só um par de halteres e o chão.", days: 3 },
    ],
  },
  pricing: {
    title: "Quanto custa.",
    monthly: { price: "R$ 19,90", period: "por mês" },
    yearly: { price: "R$ 149,90", period: "por ano", note: "dá R$ 12,49 por mês" },
    trial: "Os primeiros 14 dias são grátis em qualquer plano.",
    founder: "Quem está na lista de espera ganha 1 mês grátis no lugar dos 14 dias.",
  },
  waitlist: {
    title: "Entre na lista.",
    body: "Te aviso por e-mail quando o Halto sair. Nada além disso.",
    email: "Seu e-mail",
    emailPlaceholder: "voce@email.com",
    phone: "Seu celular",
    iphone: "iPhone",
    android: "Android",
    trainer: "Treino com personal trainer",
    submit: "Entrar na lista",
    sending: "Enviando…",
    consent: "Você sai da lista quando quiser, com um clique no e-mail.",
    privacy: "Privacidade",
    done: "Pronto, você está na lista. Confira seu e-mail para confirmar.",
    invalid: "Esse e-mail parece incompleto. Confira e tente de novo.",
    failed: "Não deu para enviar agora. Tente de novo em alguns minutos.",
  },
  faq: {
    title: "Perguntas",
    items: [
      {
        q: "Quando o Halto sai?",
        a: "Primeiro no iPhone, assim que a Apple aprovar. Quem está na lista fica sabendo antes de todo mundo.",
      },
      {
        q: "E no Android?",
        a: "Está sendo feito. Marque Android na lista e eu te aviso quando sair.",
      },
      {
        q: "O que acontece com o meu áudio?",
        a: "Ele é transcrito e descartado na hora; o Halto não guarda gravação nenhuma. Fica o texto do que você disse e a série, e no app você exporta ou apaga tudo quando quiser.",
      },
      {
        q: "Preciso falar de um jeito certo?",
        a: "Não. Fale como falaria com o parceiro de treino: “supino, 60, 10” já basta. Dá para corrigir falando também.",
      },
      {
        q: "Funciona com a música alta da academia?",
        a: "Sim. O teste de voz teve frases gravadas com música alta e sem fôlego, e o Halto acertou.",
      },
    ],
  },
  footer: {
    tagline: "Treino registrado na voz.",
    story: "Bastidores",
    privacy: "Privacidade",
    terms: "Termos",
    support: "Suporte",
    langSwitch: { label: "English", href: "/en/" },
  },
};

export type Content = typeof pt;

const en: Content = {
  ...pt,
  lang: "en",
  locale: "en-US",
  path: "/en/",
  meta: {
    title: "Halto: log your workout by talking",
    description:
      "Hold the button, say the exercise, the weight and the reps, and Halto logs the set. The waitlist is open: join and get a free month.",
  },
  nav: { story: "Behind the build", join: "Join the waitlist", skip: "Skip to content", home: "Halto, home" },
  hero: {
    ...pt.hero,
    title: ["Hold,", "talk,", "done."],
    lede: "Log every set of your workout by talking. Hold the button, say the exercise, the weight and the reps, and Halto writes it down.",
    note: "iPhone first, Android next. Join the waitlist and get a free month.",
    hold: "Hold to log",
    listening: "Listening…",
    workout: "Workout A",
    edit: "Finish",
    today: "Today",
    rest: "rest",
    undo: "Undo",
    scheme: "4 sets · 8–12 reps",
    perSide: "per side",
    bar: "20 kg bar",
    utterances: [
      {
        words: [{ text: "bench" }, { text: "press," }, { text: "sixty kilos,", num: "load" }, { text: "ten reps", num: "reps" }],
        exercise: "Barbell bench press",
        load: 60,
        reps: 10,
        target: { load: 57.5, reps: 10 },
        lastTime: "Last time: 57.5 kg × 10 · 57.5 kg × 9 · 55 kg × 10",
        record: "Record on Barbell bench press: 60 kg",
      },
      {
        words: [{ text: "squat," }, { text: "eighty-five,", num: "load" }, { text: "eight", num: "reps" }],
        exercise: "Barbell back squat",
        load: 85,
        reps: 8,
        target: { load: 85, reps: 8 },
        lastTime: "Last time: 82.5 kg × 8 · 82.5 kg × 8 · 80 kg × 9",
      },
      {
        words: [{ text: "same" }, { text: "again," }, { text: "but" }, { text: "nine", num: "reps" }],
        exercise: "Barbell back squat",
        load: 85,
        reps: 9,
        target: { load: 85, reps: 8 },
        lastTime: "Last time: 82.5 kg × 8 · 82.5 kg × 8 · 80 kg × 9",
      },
    ],
  },
  taps: {
    ...pt.taps,
    title: "One set, two ways.",
    typing: "Typing",
    talking: "Talking",
    typingSteps: [
      "Open the exercise",
      "Tap “add set”",
      "Tap the weight field",
      "Type 6 and 0",
      "Tap the reps field",
      "Type 1 and 0",
      "Save",
    ],
    talkingSteps: ["Hold the button and talk"],
    tapsUnit: (n: number) => (n === 1 ? "tap" : "taps"),
    body: "Logging 60 kg × 10 by typing takes about nine taps, with sweaty hands and the rest timer running. Talking, it's one tap and the time it takes to say it. If something's missing, the set waits as a draft for you to finish.",
  },
  equipment: {
    ...pt.equipment,
    title: "The app draws what you lifted.",
    body: "Every exercise opens with a drawing of your heaviest set: the plates on the bar, the dumbbells, the pin in the stack. You know what to load without doing plate math.",
    stages: [
      { kind: "barbell", total: 85, caption: "25 + 5 + 2.5 per side · 20 kg bar" },
      { kind: "dumbbells", total: 14, caption: "14 kg in each hand" },
      { kind: "machine", total: 7, caption: "Pin on plate 7" },
      { kind: "pullUp", total: 10, caption: "Bodyweight + 10 kg" },
    ],
    units: { barbell: "kg", dumbbells: "kg", machine: "plate", pullUp: "kg extra" },
  },
  proof: {
    ...pt.proof,
    title: "Your numbers, no spreadsheet.",
    body: "Records, this week against last, the month's calendar and how many sets each muscle got. All of it comes from the sets you said out loud.",
    screens: [
      { file: "fim-recorde", caption: "End of the workout: the record loaded on the bar and the total against last time." },
      { file: "historico-resumo", caption: "Weeks in a row, this week against last and the month on a calendar." },
      { file: "exercicio-progresso", caption: "Every exercise with its record and the heaviest set of each workout." },
      { file: "conquistas", caption: "Achievements drawn as plates." },
    ],
    voiceNumber: "24 of 24",
    voiceTitle: "in the blind voice test.",
    voiceBody:
      "We recorded 80 real sentences: with loud music, out of breath, in kilos and in pounds, in Portuguese and in English. 56 were used to tune Halto and 24 were kept for the final test, sentences it had never heard. It got every one. Counting all 80, it got 78.",
  },
  routines: {
    ...pt.routines,
    title: "Not sure what to train today?",
    body: "Start from a ready-made routine and change whatever you like later. Halto remembers which workout comes next.",
    perWeek: (n: number) => `${n}× a week`,
    items: [
      { name: "Full Body", summary: "The whole body every workout, alternating A and B. A good start.", days: 3 },
      { name: "Upper/Lower", summary: "Upper body one day, legs the next.", days: 4 },
      { name: "ABC split", summary: "Chest and triceps, back and biceps, legs and shoulders.", days: 3 },
      { name: "Push/Pull/Legs", summary: "Push, pull and legs, for people who already train.", days: 6 },
      { name: "Machines only", summary: "All machines, no barbell or dumbbells.", days: 3 },
      { name: "Home with dumbbells", summary: "Just a pair of dumbbells and the floor.", days: 3 },
    ],
  },
  pricing: {
    title: "What it costs.",
    monthly: { price: "R$ 19.90", period: "a month" },
    yearly: { price: "R$ 149.90", period: "a year", note: "R$ 12.49 a month" },
    trial: "The first 14 days are free on either plan.",
    founder: "People on the waitlist get a free month instead of 14 days.",
  },
  waitlist: {
    title: "Join the waitlist.",
    body: "I'll email you when Halto comes out. Nothing else.",
    email: "Your email",
    emailPlaceholder: "you@email.com",
    phone: "Your phone",
    iphone: "iPhone",
    android: "Android",
    trainer: "I train with a personal trainer",
    submit: "Join the waitlist",
    sending: "Sending…",
    consent: "Leave the list whenever you want, with one click in the email.",
    privacy: "Privacy",
    done: "Done, you're on the list. Check your email to confirm.",
    invalid: "That email looks incomplete. Check it and try again.",
    failed: "Couldn't send it right now. Try again in a few minutes.",
  },
  faq: {
    title: "Questions",
    items: [
      { q: "When does Halto come out?", a: "On iPhone first, as soon as Apple approves it. People on the waitlist hear before anyone else." },
      { q: "What about Android?", a: "It's being built. Pick Android on the waitlist and I'll let you know when it's out." },
      { q: "What happens to my audio?", a: "It's transcribed and thrown away right away; Halto keeps no recordings. What stays is the text of what you said and the set, and you can export or delete all of it in the app." },
      { q: "Do I have to say it a certain way?", a: "No. Say it like you'd tell your training partner: “bench, 60, 10” is enough. You can fix a set by talking, too." },
      { q: "Does it work with loud gym music?", a: "Yes. The voice test had sentences recorded with loud music and out of breath, and Halto got them right." },
    ],
  },
  footer: {
    tagline: "Workouts logged by voice.",
    story: "Behind the build",
    privacy: "Privacy",
    terms: "Terms",
    support: "Support",
    langSwitch: { label: "Português", href: "/" },
  },
};

export const content: Record<Lang, Content> = { pt, en };
export const CONTACT = "oi@usehalto.com";
