import type { Language } from '../types/data';

export interface TranslationDictionary {
  brand: {
    badge: string;
    shortTitle: string;
    watermark: string;
    updatedLabel: string;
  };
  nav: {
    overview: string;
    treatments: string;
    timeline: string;
    global: string;
    remission: string;
    explorer: string;
    methodology: string;
    primaryAria: string;
    mobileAria: string;
    languageAria: string;
  };
  exportBtn: {
    idle: string;
    exporting: string;
    done: string;
    error: string;
    sourcePrefix: string;
  };
  states: {
    loading: string;
    unavailableTitle: string;
    unavailableBody: string;
    emptyTitle: string;
    emptyBody: string;
  };
  hero: {
    eyebrow: string;
    headline: string;
    lede: string;
    kpis: {
      publicationsLabel: string;
      publicationsSub: string;
      trialsLabel: string;
      trialsSub: string;
      positiveLabel: string;
      positiveSub: string;
      remissionLabel: string;
      remissionSubPrefix: string;
      yearShortUnit: string;
    };
    hopefulNote: string;
  };
  treatments: {
    sectionNum: string;
    title: string;
    lede: string;
    figureEyebrow: string;
    chartTitle: string;
    chartSubtitle: string;
    modePct: string;
    modeCount: string;
    domainAll: string;
    domainFilterLabel: string;
    activeFilterPrefix: string;
    directions: {
      significant_improvement: string;
      partial_improvement: string;
      no_difference: string;
      inconclusive: string;
    };
    stats: {
      studies: string;
      rcts: string;
      metaAnalyses: string;
      trials: string;
      positiveRate: string;
    };
    sourceCaption: string;
    clinicalNoteTitle: string;
    clinicalNoteBody: string;
    cardsToggleShow: string;
    cardsToggleHide: string;
    categoryLabels: {
      psychotherapy: string;
      pharmacotherapy: string;
      digital: string;
      generalist: string;
    };
  };
  timeline: {
    sectionNum: string;
    title: string;
    lede: string;
    figureEyebrow: string;
    chartTitle: string;
    chartSubtitle: string;
    viewAll: string;
    viewClinical: string;
    viewByTherapy: string;
    series: {
      totalPublications: string;
      highEvidence: string;
      clinicalTrials: string;
      remissionMentions: string;
    };
    axisLeftTotal: string;
    axisRightClinical: string;
    axisCount: string;
    sourceCaption: string;
    insightLabel: string;
    insightBody: string;
  };
  global: {
    sectionNum: string;
    title: string;
    lede: string;
    rankingEyebrow: string;
    rankingTitle: string;
    rankingSubtitle: string;
    metricTrials: string;
    metricRecruiting: string;
    metricPublications: string;
    recruitingTag: string;
    trialsShort: string;
    pubsShort: string;
    regionsHeading: string;
    countriesWithTrialsLabel: string;
    rankingSource: string;
    scatterEyebrow: string;
    scatterTitle: string;
    scatterSubtitle: string;
    scatterXAxis: string;
    scatterYTrials: string;
    scatterYPublications: string;
    bubbleSizeNote: string;
    tooltip: {
      trials: string;
      recruiting: string;
      publications: string;
      psychiatrists: string;
      psychologists: string;
      nurses: string;
      workforce: string;
      whoYear: string;
      per100k: string;
    };
    scatterSource: string;
    accessGapTitle: string;
    accessGapBody: string;
  };
  remission: {
    sectionNum: string;
    title: string;
    lede: string;
    figureEyebrow: string;
    chartTitle: string;
    chartSubtitle: string;
    xAxisLabel: string;
    yAxisLabel: string;
    yearsUnit: string;
    distinctionTitle: string;
    symptomaticTitle: string;
    symptomaticBody: string;
    functionalTitle: string;
    functionalBody: string;
    sourceCaption: string;
    reviewsHeading: string;
    reviewsSub: string;
    studiesUnit: string;
    participantsUnit: string;
    openDoi: string;
  };
  explorer: {
    sectionNum: string;
    title: string;
    lede: string;
    searchPlaceholder: string;
    allTherapies: string;
    allDesigns: string;
    allDirections: string;
    verifiedOnly: string;
    resetFilters: string;
    showingCount: string;
    quoteVerified: string;
    quoteUnverified: string;
    literalQuoteLabel: string;
    reportedMetricLabel: string;
    comparatorLabel: string;
    sampleSizeLabel: string;
    openSource: string;
    openDoi: string;
    prevPage: string;
    nextPage: string;
    pageOf: string;
    noMatchesTitle: string;
    noMatchesBody: string;
    extractionMethods: {
      ollama_qwen: string;
      deterministic_clinical_parser: string;
    };
  };
  methodology: {
    sectionNum: string;
    title: string;
    lede: string;
    architectureTitle: string;
    orchestrator: string;
    compute: string;
    extractor: string;
    pipelineVersion: string;
    lastGenerated: string;
    sourcesTitle: string;
    recordsIngested: string;
    qualityGateTitle: string;
    passRate: string;
    totalCandidates: string;
    extractedRecords: string;
    quoteVerified: string;
    quarantined: string;
    extractionBreakdown: string;
    disclaimerTitle: string;
    disclaimerBody: string;
    crisisSupport: string;
    aiNoteTitle: string;
    aiNoteBody: string;
    colophonTagline: string;
  };
  regions: Record<string, string>;
  designs: Record<string, string>;
  domains: Record<string, string>;
  therapies: Record<string, string>;
}

export const translations: Record<Language, TranslationDictionary> = {
  pt: {
    brand: {
      badge: 'Observatório Global de Evidências · TPB',
      shortTitle: 'Observatório TPB',
      watermark: 'Observatório Global de Evidências · TPB',
      updatedLabel: 'Atualizado em',
    },
    nav: {
      overview: 'Visão Geral',
      treatments: 'Tratamentos',
      timeline: 'Evolução',
      global: 'Mapa Global',
      remission: 'Remissão',
      explorer: 'Estudos',
      methodology: 'Metodologia',
      primaryAria: 'Navegação principal',
      mobileAria: 'Seções da página',
      languageAria: 'Alternar idioma',
    },
    exportBtn: {
      idle: 'Baixar PNG',
      exporting: 'Gerando...',
      done: 'PNG salvo!',
      error: 'Erro ao exportar',
      sourcePrefix: 'Fonte:',
    },
    states: {
      loading: 'Carregando dados científicos auditados...',
      unavailableTitle: 'Conjunto de dados ainda indisponível',
      unavailableBody:
        'Este painel carrega dados estáticos gerados pelo pipeline em /data/. Execute o pipeline ou verifique os arquivos JSON.',
      emptyTitle: 'Sem registros disponíveis',
      emptyBody: 'Nenhum registro corresponde aos critérios atuais.',
    },
    hero: {
      eyebrow: 'Síntese Científica Global · Evidências Auditadas',
      headline:
        'O que a ciência global mostra sobre recuperação no Transtorno de Personalidade Borderline',
      lede: 'Durante décadas, o Transtorno de Personalidade Borderline (TPB) foi cercado por estigma e pessimismo clínico. Hoje, milhares de estudos, ensaios clínicos controlados e coortes de longo prazo revelam outra história: com psicoterapias estruturadas baseadas em evidências, a remissão sustentada é a regra — não a exceção.',
      kpis: {
        publicationsLabel: 'Estudos Analisados',
        publicationsSub: 'estudos clínicos de alta evidência auditados',
        trialsLabel: 'Ensaios Clínicos Globais',
        trialsSub: 'recrutando agora · pesquisa em {countries} países',
        positiveLabel: 'Evidência de Melhora',
        positiveSub: 'em estudos conclusivos auditados ({therapies} modalidades)',
        remissionLabel: 'Remissão em 10 Anos',
        remissionSubPrefix: 'Marco longitudinal:',
        yearShortUnit: 'a',
      },
      hopefulNote:
        'Todos os números abaixo provêm de publicações indexadas (PubMed, OpenAlex, ClinicalTrials.gov e OMS), com verificação automatizada de citações literais.',
    },
    treatments: {
      sectionNum: '01',
      title: 'O que funciona melhor? Evidências por abordagem',
      lede: 'A comparação entre estudos auditados mostra por que psicoterapias especializadas e estruturadas são o tratamento de primeira linha no TPB — apresentando resultados consistentes em múltiplos domínios clínicos.',
      figureEyebrow: 'FIGURA 01 · EFICÁCIA POR ABORDAGEM TERAPÊUTICA',
      chartTitle: 'Direção dos resultados em estudos auditados por tratamento',
      chartSubtitle:
        'Contagem e proporção de estudos clínicos verificados segundo o desfecho reportado. Filtre por domínio clínico para explorar evidências específicas.',
      modePct: 'Proporção (%)',
      modeCount: 'Nº de Estudos',
      domainAll: 'Todos os domínios',
      domainFilterLabel: 'Domínio clínico:',
      activeFilterPrefix: 'Filtro ativo:',
      directions: {
        significant_improvement: 'Melhora Significativa',
        partial_improvement: 'Melhora Parcial',
        no_difference: 'Sem Diferença',
        inconclusive: 'Inconclusivo',
      },
      stats: {
        studies: 'estudos',
        rcts: 'ECRs',
        metaAnalyses: 'meta-análises',
        trials: 'ensaios clínicos',
        positiveRate: 'evidência positiva',
      },
      sourceCaption:
        'PubMed, OpenAlex & ClinicalTrials.gov · Auditoria automatizada com verificação literal de resumos (Observatório TPB)',
      clinicalNoteTitle: 'Nota clínica: por que psicoterapias estruturadas são primeira linha',
      clinicalNoteBody:
        'Diretrizes internacionais (NICE, APA e revisões Cochrane) recomendam psicoterapias estruturadas — como DBT, MBT, Terapia do Esquema, TFP e GPM — como tratamento central do TPB. Nenhum medicamento demonstrou remissão do transtorno como um todo; a farmacoterapia cumpre papel adjuvante e criterioso para comorbidades específicas (como depressão maior, ansiedade grave ou insônia), sempre em acompanhamento médico.',
      cardsToggleShow: 'Ver fichas detalhadas das modalidades',
      cardsToggleHide: 'Ocultar fichas das modalidades',
      categoryLabels: {
        psychotherapy: 'Psicoterapia',
        pharmacotherapy: 'Farmacoterapia (Adjuvante)',
        digital: 'Digital & Híbrida',
        generalist: 'Manejo Generalista',
      },
    },
    timeline: {
      sectionNum: '02',
      title: 'A virada da ciência: evolução das evidências no tempo',
      lede: 'Nas últimas décadas, a pesquisa sobre TPB deixou a margem da psiquiatria para se tornar um dos campos mais ativos da psicoterapia baseada em evidências — com crescimento acelerado de ensaios clínicos e foco explícito em remissão e recuperação.',
      figureEyebrow: 'FIGURA 02 · TRAJETÓRIA HISTÓRICA DA PESQUISA',
      chartTitle: 'Crescimento anual de publicações, ensaios clínicos e foco em recuperação',
      chartSubtitle:
        'Evolução temporal da literatura global sobre TPB, destacando estudos de alta evidência e pesquisas que mensuram remissão e qualidade de vida.',
      viewAll: 'Panorama Completo',
      viewClinical: 'Estudos Clínicos & Remissão',
      viewByTherapy: 'Por Abordagem',
      series: {
        totalPublications: 'Publicações Globais',
        highEvidence: 'Alta Evidência (ECR/Meta)',
        clinicalTrials: 'Ensaios Clínicos Iniciados',
        remissionMentions: 'Foco em Remissão/Recuperação',
      },
      axisLeftTotal: 'Publicações / ano',
      axisRightClinical: 'Estudos clínicos & menções / ano',
      axisCount: 'Estudos / ano',
      sourceCaption:
        'OpenAlex, PubMed & ClinicalTrials.gov · Série histórica agregada por ano de publicação/início',
      insightLabel: 'O que essa curva revela',
      insightBody:
        'Mais do que volume acadêmico, a curva mostra uma mudança de paradigma: cresce de forma constante a parcela de pesquisas dedicadas a testar intervenções concretas e medir recuperação funcional, substituindo narrativas fatalistas por dados replicáveis.',
    },
    global: {
      sectionNum: '03',
      title: 'Panorama global: ensaios clínicos vs. acesso ao cuidado',
      lede: 'A ciência sobre TPB avança em dezenas de países, mas os dados da Organização Mundial da Saúde (OMS) expõem uma desigualdade profunda: a pesquisa e os especialistas em saúde mental concentram-se em poucos polos de alta renda.',
      rankingEyebrow: 'FIGURA 03A · CONCENTRAÇÃO GEOGRÁFICA DA PESQUISA',
      rankingTitle: 'Onde acontecem os ensaios clínicos e publicações globais sobre TPB',
      rankingSubtitle:
        'Principais países em volume de pesquisa clínica e estudos atualmente recrutando participantes.',
      metricTrials: 'Ensaios Clínicos',
      metricRecruiting: 'Recrutando Agora',
      metricPublications: 'Publicações',
      recruitingTag: 'recrutando',
      trialsShort: 'ensaios',
      pubsShort: 'pub.',
      regionsHeading: 'Distribuição por região',
      countriesWithTrialsLabel: 'países com ensaios clínicos registrados',
      rankingSource: 'ClinicalTrials.gov API v2 & OpenAlex · Dados consolidados por país',
      scatterEyebrow: 'FIGURA 03B · LACUNA GLOBAL DE ACESSO',
      scatterTitle: 'Força de trabalho em saúde mental (OMS) vs. pesquisa clínica em TPB',
      scatterSubtitle:
        'Cada bolha representa um país. O eixo horizontal mede psiquiatras, psicólogos e enfermeiros de saúde mental por 100 mil habitantes; o tamanho reflete o volume de publicações.',
      scatterXAxis: 'Profissionais de saúde mental por 100 mil hab. (OMS)',
      scatterYTrials: 'Ensaios clínicos em TPB',
      scatterYPublications: 'Publicações sobre TPB',
      bubbleSizeNote: 'Tamanho da bolha = volume de publicações',
      tooltip: {
        trials: 'Ensaios clínicos',
        recruiting: 'Recrutando agora',
        publications: 'Publicações',
        psychiatrists: 'Psiquiatras',
        psychologists: 'Psicólogos',
        nurses: 'Enfermeiros de saúde mental',
        workforce: 'Força de trabalho total',
        whoYear: 'Referência OMS',
        per100k: '/ 100 mil hab.',
      },
      scatterSource:
        'OMS (Global Health Observatory — psiquiatras, psicólogos e enfermeiros de saúde mental / 100k hab.) cruzado com ClinicalTrials.gov & OpenAlex',
      accessGapTitle: 'O desafio da escala e do acesso',
      accessGapBody:
        'Enquanto países com mais de 40 profissionais de saúde mental por 100 mil habitantes lideram ensaios de terapias intensivas, grandes regiões da América Latina, África e Ásia ainda têm escassez de especialistas. Modelos escaláveis como Manejo Psiquiátrico Geral (GPM), STEPPS e terapias digitais/híbridas surgem como pontes essenciais para democratizar o cuidado.',
    },
    remission: {
      sectionNum: '04',
      title: 'A trajetória da esperança: remissão ao longo do tempo',
      lede: 'Os maiores estudos longitudinais da história da psiquiatria — acompanhando pacientes por mais de uma década — demoliram o mito de que o TPB seria imutável ou "sem cura".',
      figureEyebrow: 'FIGURA 04 · CURVA LONGITUDINAL DE REMISSÃO',
      chartTitle: 'Remissão sintomática acumulada ao longo dos anos de acompanhamento',
      chartSubtitle:
        'Percentual acumulado de participantes que alcançaram remissão sintomática sustentada (≥ 2 anos sem preencher critérios diagnósticos), segundo o estudo longitudinal de referência MSAD.',
      xAxisLabel: 'Anos de acompanhamento',
      yAxisLabel: 'Remissão acumulada (%)',
      yearsUnit: 'anos',
      distinctionTitle: 'Entendendo dois conceitos essenciais na recuperação',
      symptomaticTitle: 'Remissão Sintomática',
      symptomaticBody:
        'Deixar de preencher critérios diagnósticos do TPB de forma sustentada (≥ 2 anos). Nos dados do MSAD (Zanarini et al.), alcançada por 93% em 10 anos (e 99% em 16 anos), com baixas taxas de recaída; na coorte independente CLPS (Gunderson et al., 2011), 85% atingiram remissão em 10 anos.',
      functionalTitle: 'Recuperação Psicossocial Plena',
      functionalBody:
        'Combina remissão sintomática com boa autonomia vocacional e relações interpessoais satisfatórias. É mais gradual que a remissão de sintomas, reforçando a importância de acesso precoce à psicoterapia e reabilitação psicossocial.',
      sourceCaption:
        'McLean Study of Adult Development (MSAD — Zanarini et al., Am J Psychiatry) e revisões sistemáticas de referência',
      reviewsHeading: 'Revisões sistemáticas e estudos longitudinais de referência',
      reviewsSub:
        'Marcos peer-reviewed que fundamentam o consenso científico atual sobre prognóstico e eficácia terapêutica no TPB.',
      studiesUnit: 'estudos',
      participantsUnit: 'participantes',
      openDoi: 'Abrir DOI',
    },
    explorer: {
      sectionNum: '05',
      title: 'Explorador de evidências auditadas',
      lede: 'Consulte diretamente os estudos que alimentam os gráficos acima. Cada registro exibe o desenho metodológico, a direção do achado e o trecho literal verificado no resumo original.',
      searchPlaceholder: 'Buscar por título, terapia, país, citação ou DOI...',
      allTherapies: 'Todas as terapias',
      allDesigns: 'Todos os desenhos',
      allDirections: 'Todos os resultados',
      verifiedOnly: 'Apenas citações verificadas',
      resetFilters: 'Limpar filtros',
      showingCount: 'Exibindo {shown} de {total} estudos auditados',
      quoteVerified: 'Citação Verificada',
      quoteUnverified: 'Resumo Auditado',
      literalQuoteLabel: 'Trecho literal verificado do resumo original',
      reportedMetricLabel: 'Achado reportado:',
      comparatorLabel: 'Comparador:',
      sampleSizeLabel: 'Amostra:',
      openSource: 'Abrir fonte',
      openDoi: 'DOI',
      prevPage: 'Anterior',
      nextPage: 'Próxima',
      pageOf: 'Página {page} de {totalPages}',
      noMatchesTitle: 'Nenhum estudo encontrado para esses filtros',
      noMatchesBody: 'Tente remover um filtro ou usar termos mais amplos na busca.',
      extractionMethods: {
        ollama_qwen: 'Ollama Qwen (Auditado)',
        deterministic_clinical_parser: 'Parser Clínico Determinístico',
      },
    },
    methodology: {
      sectionNum: '06',
      title: 'Transparência metodológica & arquitetura',
      lede: 'Este observatório segue princípios estritos de rastreabilidade científica: zero dados fabricados, auditoria automatizada de citações literais (Quality Gate) e separação clara entre literatura agregada e coortes longitudinais de referência.',
      architectureTitle: 'Arquitetura do Pipeline de Dados',
      orchestrator: 'Orquestração',
      compute: 'Processamento & Lakehouse',
      extractor: 'Extração & Verificação',
      pipelineVersion: 'Versão do pipeline',
      lastGenerated: 'Última geração',
      sourcesTitle: 'Fontes Científicas Integradas',
      recordsIngested: 'registros ingeridos',
      qualityGateTitle: 'Quality Gate — Auditoria de Citações',
      passRate: 'Taxa de aprovação',
      totalCandidates: 'Candidatos avaliados',
      extractedRecords: 'Registros extraídos',
      quoteVerified: 'Citações verificadas',
      quarantined: 'Em quarentena',
      extractionBreakdown: 'Métodos de extração aplicados',
      disclaimerTitle: 'Aviso clínico e informativo',
      disclaimerBody:
        'Este observatório tem finalidade estritamente educacional e de divulgação científica. Ele sintetiza evidências publicadas em periódicos revisados por pares e registros públicos de ensaios clínicos, mas não constitui diagnóstico, prescrição ou substituto para avaliação individualizada por psicólogos e psiquiatras qualificados.',
      crisisSupport:
        'Se você ou alguém próximo estiver passando por uma crise emocional intensa, procure apoio imediatamente: no Brasil, ligue 188 (CVV — Centro de Valorização da Vida, gratuito e 24h) ou acesse cvv.org.br; nos EUA/Canadá, ligue ou envie SMS para 988; em outros países, procure os serviços locais de emergência ou findahelpline.com.',
      aiNoteTitle: 'Engenharia e curadoria assistidas por agentes de IA',
      aiNoteBody:
        'Este observatório foi construído com agentes orquestrados de engenharia de dados, desenvolvimento web e revisão de literatura médica. Todas as extrações automatizadas passam por verificação determinística de citações literais contra os resumos originais e revisão dos marcos longitudinais peer-reviewed.',
      colophonTagline:
        'Ciência aberta, dados auditados e comunicação em saúde mental baseada em evidências.',
    },
    regions: {
      Europe: 'Europa',
      Americas: 'Américas',
      'North America': 'América do Norte',
      'Latin America': 'América Latina',
      'Latin America & Caribbean': 'América Latina e Caribe',
      Asia: 'Ásia',
      'Asia-Pacific': 'Ásia-Pacífico',
      'Western Pacific': 'Pacífico Ocidental',
      'South-East Asia': 'Sudeste Asiático',
      'Eastern Mediterranean': 'Mediterrâneo Oriental',
      'Middle East': 'Oriente Médio',
      Oceania: 'Oceania',
      Africa: 'África',
      Other: 'Outras regiões',
    },
    designs: {
      'Meta-Analysis': 'Meta-Análise',
      'Systematic Review': 'Revisão Sistemática',
      RCT: 'Ensaio Clínico Randomizado (ECR)',
      'Longitudinal Cohort': 'Coorte Longitudinal',
      'Interventional Trial': 'Ensaio Intervencional',
      'Observational Study': 'Estudo Observacional',
      'Clinical Trial': 'Ensaio Clínico',
    },
    domains: {
      remission: 'Remissão e Recuperação',
      self_harm_suicidality: 'Autoagressão e Suicidalidade',
      bpd_severity: 'Gravidade dos Sintomas',
      symptom_severity: 'Gravidade dos Sintomas',
      emotion_regulation: 'Regulação Emocional',
      interpersonal_functioning: 'Funcionamento Interpessoal',
      quality_of_life: 'Qualidade de Vida',
      depression_anxiety: 'Depressão e Ansiedade',
      hospitalization_crisis: 'Internações e Crises',
      general_functioning: 'Funcionamento Global',
    },
    therapies: {
      DBT: 'DBT',
      MBT: 'MBT',
      'Schema Therapy': 'Terapia do Esquema',
      TFP: 'TFP',
      GPM: 'GPM',
      STEPPS: 'STEPPS',
      'CBT & ACT': 'TCC & ACT',
      'Digital & Blended': 'Digital & Híbrido',
      Pharmacotherapy: 'Farmacoterapia',
      Other: 'Outras',
    },
  },
  en: {
    brand: {
      badge: 'Global Evidence Observatory · BPD',
      shortTitle: 'BPD Observatory',
      watermark: 'Global Evidence Observatory · BPD',
      updatedLabel: 'Updated',
    },
    nav: {
      overview: 'Overview',
      treatments: 'Treatments',
      timeline: 'Timeline',
      global: 'Global Map',
      remission: 'Remission',
      explorer: 'Studies',
      methodology: 'Methodology',
      primaryAria: 'Primary navigation',
      mobileAria: 'Page sections',
      languageAria: 'Switch language',
    },
    exportBtn: {
      idle: 'Download PNG',
      exporting: 'Rendering...',
      done: 'PNG saved!',
      error: 'Export failed',
      sourcePrefix: 'Source:',
    },
    states: {
      loading: 'Loading audited scientific datasets...',
      unavailableTitle: 'Dataset currently unavailable',
      unavailableBody:
        'This view reads static JSON files generated by the data pipeline in /data/. Run the pipeline or verify the published files.',
      emptyTitle: 'No records available',
      emptyBody: 'No records match the current selection.',
    },
    hero: {
      eyebrow: 'Global Scientific Synthesis · Audited Evidence',
      headline:
        'What global science reveals about recovery in Borderline Personality Disorder',
      lede: 'For decades, Borderline Personality Disorder (BPD) was surrounded by stigma and clinical pessimism. Today, thousands of studies, randomized controlled trials, and long-term cohorts tell a different story: with structured, evidence-based psychotherapies, sustained remission is the norm—not the exception.',
      kpis: {
        publicationsLabel: 'Studies Analyzed',
        publicationsSub: 'high-evidence clinical studies audited',
        trialsLabel: 'Global Clinical Trials',
        trialsSub: 'recruiting now · research across {countries} countries',
        positiveLabel: 'Improvement Evidence',
        positiveSub: 'across conclusive audited studies ({therapies} modalities)',
        remissionLabel: '10-Year Remission',
        remissionSubPrefix: 'Longitudinal benchmark:',
        yearShortUnit: 'y',
      },
      hopefulNote:
        'Every figure below is grounded in indexed scientific records (PubMed, OpenAlex, ClinicalTrials.gov, and WHO) with automated literal-quote verification.',
    },
    treatments: {
      sectionNum: '01',
      title: 'What works best? Evidence by therapeutic approach',
      lede: 'Audited clinical studies explain why structured, specialized psychotherapies serve as first-line treatment for BPD—delivering consistent improvements across core symptom and functioning domains.',
      figureEyebrow: 'FIGURE 01 · EFFICACY BY THERAPEUTIC APPROACH',
      chartTitle: 'Outcome direction across audited studies by treatment',
      chartSubtitle:
        'Share and count of verified clinical studies by reported direction. Filter by outcome domain to inspect domain-specific evidence.',
      modePct: 'Share (%)',
      modeCount: 'Study Count',
      domainAll: 'All domains',
      domainFilterLabel: 'Outcome domain:',
      activeFilterPrefix: 'Active filter:',
      directions: {
        significant_improvement: 'Significant Improvement',
        partial_improvement: 'Partial Improvement',
        no_difference: 'No Difference',
        inconclusive: 'Inconclusive',
      },
      stats: {
        studies: 'studies',
        rcts: 'RCTs',
        metaAnalyses: 'meta-analyses',
        trials: 'clinical trials',
        positiveRate: 'positive evidence',
      },
      sourceCaption:
        'PubMed, OpenAlex & ClinicalTrials.gov · Automated audit with literal abstract quote verification (BPD Observatory)',
      clinicalNoteTitle: 'Clinical context: why structured psychotherapies are first-line',
      clinicalNoteBody:
        'International clinical guidelines (NICE, APA, and Cochrane reviews) establish structured psychotherapies—including DBT, MBT, Schema Therapy, TFP, and GPM—as primary treatment for BPD. No medication has been proven to bring core BPD into remission; pharmacotherapy plays a careful, adjunctive role targeting co-occurring conditions (such as major depression, severe anxiety, or insomnia) under medical supervision.',
      cardsToggleShow: 'Show detailed modality profiles',
      cardsToggleHide: 'Hide modality profiles',
      categoryLabels: {
        psychotherapy: 'Psychotherapy',
        pharmacotherapy: 'Pharmacotherapy (Adjunctive)',
        digital: 'Digital & Blended',
        generalist: 'Generalist Management',
      },
    },
    timeline: {
      sectionNum: '02',
      title: 'The scientific turning point: evidence over time',
      lede: 'Over recent decades, BPD research moved from the margins of psychiatry to the forefront of evidence-based psychotherapy—marked by surging clinical trials and an explicit focus on remission and recovery.',
      figureEyebrow: 'FIGURE 02 · HISTORICAL RESEARCH TRAJECTORY',
      chartTitle: 'Annual growth in publications, clinical trials, and recovery focus',
      chartSubtitle:
        'Historical trajectory of global BPD literature, tracking high-evidence clinical studies, newly started trials, and explicit mentions of remission and recovery.',
      viewAll: 'Full Overview',
      viewClinical: 'Clinical Studies & Remission',
      viewByTherapy: 'By Therapy',
      series: {
        totalPublications: 'Global Publications',
        highEvidence: 'High-Evidence (RCT/Meta)',
        clinicalTrials: 'Clinical Trials Started',
        remissionMentions: 'Remission & Recovery Focus',
      },
      axisLeftTotal: 'Publications / year',
      axisRightClinical: 'Clinical studies & mentions / year',
      axisCount: 'Studies / year',
      sourceCaption:
        'OpenAlex, PubMed & ClinicalTrials.gov · Yearly aggregated historical series',
      insightLabel: 'What this trajectory shows',
      insightBody:
        'Beyond sheer academic volume, the trend marks a clinical paradigm shift: a steadily rising share of studies rigorously test concrete therapies and measure long-term functional recovery, replacing outdated fatalism with replicable evidence.',
    },
    global: {
      sectionNum: '03',
      title: 'Global landscape: clinical trials vs. access to care',
      lede: 'BPD science spans dozens of nations, yet World Health Organization (WHO) workforce data reveal a stark access gap: both clinical trials and mental health specialists remain heavily concentrated in high-income regions.',
      rankingEyebrow: 'FIGURE 03A · GEOGRAPHIC RESEARCH CONCENTRATION',
      rankingTitle: 'Where global BPD clinical trials and publications take place',
      rankingSubtitle:
        'Leading countries by clinical trial activity, actively recruiting studies, and published research volume.',
      metricTrials: 'Clinical Trials',
      metricRecruiting: 'Actively Recruiting',
      metricPublications: 'Publications',
      recruitingTag: 'recruiting',
      trialsShort: 'trials',
      pubsShort: 'pub.',
      regionsHeading: 'Regional distribution',
      countriesWithTrialsLabel: 'countries with registered clinical trials',
      rankingSource: 'ClinicalTrials.gov API v2 & OpenAlex · Country-level aggregation',
      scatterEyebrow: 'FIGURE 03B · GLOBAL ACCESS GAP',
      scatterTitle: 'WHO mental health workforce vs. BPD clinical research',
      scatterSubtitle:
        'Each bubble represents a country. The horizontal axis shows psychiatrists, psychologists, and mental health nurses per 100k population; bubble size reflects publication volume.',
      scatterXAxis: 'Mental health workforce per 100k population (WHO)',
      scatterYTrials: 'BPD clinical trials',
      scatterYPublications: 'BPD publications',
      bubbleSizeNote: 'Bubble size = publication volume',
      tooltip: {
        trials: 'Clinical trials',
        recruiting: 'Actively recruiting',
        publications: 'Publications',
        psychiatrists: 'Psychiatrists',
        psychologists: 'Psychologists',
        nurses: 'Mental health nurses',
        workforce: 'Total workforce',
        whoYear: 'WHO data year',
        per100k: '/ 100k pop.',
      },
      scatterSource:
        'WHO Global Health Observatory (psychiatrists, psychologists, and mental health nurses per 100k) joined with ClinicalTrials.gov & OpenAlex',
      accessGapTitle: 'Closing the scale and access gap',
      accessGapBody:
        'While nations with over 40 mental health professionals per 100,000 people lead intensive psychotherapy trials, vast regions across Latin America, Africa, and Asia face severe workforce shortages. Scalable, evidence-based models such as General Psychiatric Management (GPM), STEPPS, and digital/blended interventions offer promising bridges to broader care.',
    },
    remission: {
      sectionNum: '04',
      title: 'The trajectory of hope: longitudinal remission over time',
      lede: 'The largest prospective longitudinal cohorts in psychiatry—following participants for over a decade—overturned the historic myth that BPD is untreatable or permanent.',
      figureEyebrow: 'FIGURE 04 · LONGITUDINAL REMISSION CURVE',
      chartTitle: 'Cumulative symptomatic remission across years of follow-up',
      chartSubtitle:
        'Cumulative percentage of participants achieving sustained symptomatic remission (≥ 2 years no longer meeting diagnostic criteria) in the landmark MSAD cohort.',
      xAxisLabel: 'Years of follow-up',
      yAxisLabel: 'Cumulative remission (%)',
      yearsUnit: 'years',
      distinctionTitle: 'Understanding two distinct recovery milestones',
      symptomaticTitle: 'Symptomatic Remission',
      symptomaticBody:
        'Sustained freedom from meeting BPD diagnostic criteria (for ≥ 2 years). In MSAD data (Zanarini et al.), 93% achieved remission by 10 years (and 99% by 16 years) with low relapse rates; in the independent 10-year CLPS cohort (Gunderson et al., 2011), 85% reached remission.',
      functionalTitle: 'Full Psychosocial Recovery',
      functionalBody:
        'Combines sustained symptomatic remission with stable vocational engagement and fulfilling interpersonal relationships. Because it develops more gradually than symptom relief, early access to structured therapy and social support matters deeply.',
      sourceCaption:
        'McLean Study of Adult Development (MSAD — Zanarini et al., Am J Psychiatry) & landmark systematic reviews',
      reviewsHeading: 'Landmark systematic reviews & longitudinal cohorts',
      reviewsSub:
        'Peer-reviewed milestones underpinning the modern scientific consensus on BPD prognosis and psychotherapy efficacy.',
      studiesUnit: 'studies',
      participantsUnit: 'participants',
      openDoi: 'Open DOI',
    },
    explorer: {
      sectionNum: '05',
      title: 'Audited evidence explorer',
      lede: 'Inspect the underlying studies behind the charts. Every entry lists its methodology, outcome direction, and a verbatim excerpt verified against the original abstract.',
      searchPlaceholder: 'Search by title, therapy, country, quote, or DOI...',
      allTherapies: 'All therapies',
      allDesigns: 'All study designs',
      allDirections: 'All outcomes',
      verifiedOnly: 'Verified quotes only',
      resetFilters: 'Reset filters',
      showingCount: 'Showing {shown} of {total} audited studies',
      quoteVerified: 'Verified Quote',
      quoteUnverified: 'Audited Abstract',
      literalQuoteLabel: 'Verified verbatim excerpt from original abstract',
      reportedMetricLabel: 'Reported finding:',
      comparatorLabel: 'Comparator:',
      sampleSizeLabel: 'Sample:',
      openSource: 'Open source',
      openDoi: 'DOI',
      prevPage: 'Previous',
      nextPage: 'Next',
      pageOf: 'Page {page} of {totalPages}',
      noMatchesTitle: 'No studies match your filters',
      noMatchesBody: 'Try clearing one of the filters or broadening your search terms.',
      extractionMethods: {
        ollama_qwen: 'Ollama Qwen (Audited)',
        deterministic_clinical_parser: 'Deterministic Clinical Parser',
      },
    },
    methodology: {
      sectionNum: '06',
      title: 'Methodological transparency & architecture',
      lede: 'This observatory adheres to strict scientific traceability: zero fabricated numbers, automated literal-quote verification (Quality Gate), and clear separation between aggregated literature and curated longitudinal benchmarks.',
      architectureTitle: 'Data Pipeline Architecture',
      orchestrator: 'Orchestration',
      compute: 'Compute & Lakehouse',
      extractor: 'Extraction & Verification',
      pipelineVersion: 'Pipeline version',
      lastGenerated: 'Last generated',
      sourcesTitle: 'Integrated Scientific Sources',
      recordsIngested: 'records ingested',
      qualityGateTitle: 'Quality Gate — Quote Audit',
      passRate: 'Pass rate',
      totalCandidates: 'Candidates evaluated',
      extractedRecords: 'Records extracted',
      quoteVerified: 'Quotes verified',
      quarantined: 'Quarantined',
      extractionBreakdown: 'Extraction methods applied',
      disclaimerTitle: 'Clinical & informational notice',
      disclaimerBody:
        'This observatory is strictly for educational and science-communication purposes. It synthesizes peer-reviewed literature and public clinical trial registries, and does not constitute medical advice, diagnosis, or a substitute for individualized care from qualified mental health professionals.',
      crisisSupport:
        'If you or someone you know is in acute emotional distress, please reach out for immediate support: in the US & Canada call or text 988; in Brazil call 188 (CVV, free & 24/7); worldwide, find confidential local crisis lines at findahelpline.com.',
      aiNoteTitle: 'Orchestrated AI engineering & literature review',
      aiNoteBody:
        'This observatory was engineered using orchestrated AI software, data engineering, and medical literature review agents. Automated extractions pass through deterministic literal-quote verification against original abstracts alongside peer-reviewed longitudinal benchmarks.',
      colophonTagline:
        'Open science, audited records, and evidence-based mental health communication.',
    },
    regions: {
      Europe: 'Europe',
      Americas: 'Americas',
      'North America': 'North America',
      'Latin America': 'Latin America',
      'Latin America & Caribbean': 'Latin America & Caribbean',
      Asia: 'Asia',
      'Asia-Pacific': 'Asia-Pacific',
      'Western Pacific': 'Western Pacific',
      'South-East Asia': 'South-East Asia',
      'Eastern Mediterranean': 'Eastern Mediterranean',
      'Middle East': 'Middle East',
      Oceania: 'Oceania',
      Africa: 'Africa',
      Other: 'Other regions',
    },
    designs: {
      'Meta-Analysis': 'Meta-Analysis',
      'Systematic Review': 'Systematic Review',
      RCT: 'Randomized Controlled Trial (RCT)',
      'Longitudinal Cohort': 'Longitudinal Cohort',
      'Interventional Trial': 'Interventional Trial',
      'Observational Study': 'Observational Study',
      'Clinical Trial': 'Clinical Trial',
    },
    domains: {
      remission: 'Symptom Remission & Recovery',
      self_harm_suicidality: 'Self-Harm & Suicidality',
      bpd_severity: 'BPD Symptom Severity',
      symptom_severity: 'Symptom Severity',
      emotion_regulation: 'Emotion Regulation',
      interpersonal_functioning: 'Interpersonal Functioning',
      quality_of_life: 'Quality of Life',
      depression_anxiety: 'Depression & Anxiety',
      hospitalization_crisis: 'Hospitalization & Crisis',
      general_functioning: 'General Functioning',
    },
    therapies: {
      DBT: 'DBT',
      MBT: 'MBT',
      'Schema Therapy': 'Schema Therapy',
      TFP: 'TFP',
      GPM: 'GPM',
      STEPPS: 'STEPPS',
      'CBT & ACT': 'CBT & ACT',
      'Digital & Blended': 'Digital & Blended',
      Pharmacotherapy: 'Pharmacotherapy',
      Other: 'Other',
    },
  },
};

export function translateRegion(region: string, lang: Language): string {
  return translations[lang].regions[region] || region;
}

export function translateDesign(design: string, lang: Language): string {
  return translations[lang].designs[design] || design;
}

export function translateDomain(domainId: string, lang: Language): string {
  return translations[lang].domains[domainId] || domainId.replace(/_/g, ' ');
}

export function translateTherapy(therapyId: string, lang: Language): string {
  return translations[lang].therapies[therapyId] || therapyId;
}
