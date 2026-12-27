"""Orientações trabalhistas gerais exibidas no simulador e no manual."""

MTE = "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1/escala-5x2"
EMENDA = "https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc141.htm"
PORTARIA = (
    "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/legislacao/portarias-1/portarias-vigentes-3/"
    "Portaria2041de19denovembrode2026compiladaem11.12.26.pdf"
)
CLT = "https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm"
COMERCIO = "https://www.planalto.gov.br/ccivil_03/leis/l10101compilado.htm"
REPOUSO = "https://www.planalto.gov.br/ccivil_03/leis/l0605.htm"
TST = "https://www.tst.jus.br/documents/d/guest/irr-308-_acordao-pdf#page=9"

TRANSICAO = (
    "Na referência anterior de 44 horas, era possível distribuir a jornada em seis dias com um repouso semanal. "
    "No regime geral 5x2, desde 16/12/2026 são dois repousos de 24 horas por semana e até 42 horas normais. "
    "Desde 16/12/2027 o limite é de 40 horas, com preservação do salário. A compensação, os regimes especiais e "
    "alguns contratos públicos têm condições próprias. Em geral, observe 11 horas entre jornadas e conceda descanso "
    "após, no máximo, seis dias consecutivos de trabalho. Jornadas de 8h24 exigem fundamento válido de compensação."
)

TIPOS_DE_DIA = (
    ("Sábado", "Pode integrar a jornada normal. Se já for folga, a convocação exige verificar a compensação e "
     "as condições do descanso. Se também for feriado, aplique o tratamento do feriado."),
    ("Domingo", "Pode integrar o revezamento quando a atividade estiver autorizada. A escala mensal deve "
     "manter os dois repousos e a frequência de folga dominical da categoria. Se o domingo era repouso, "
     "confira a folga compensatória e o tratamento remuneratório."),
    ("Feriado", "Confira a autorização para a atividade e as regras locais. No comércio em geral, observe "
     "a convenção coletiva e a legislação municipal. O trabalho em feriado não compensado é remunerado em dobro "
     "no regime geral, conforme a Lei nº 605/1949 e a Súmula 146 do TST."),
)

REVEZAMENTO = (
    "Dois fins de semana seguidos podem caber em certos revezamentos. No comércio em geral, deve haver pelo "
    "menos um domingo de folga a cada três semanas. Para empregadas em trabalho dominical, vale o revezamento "
    "quinzenal do art. 386 da CLT. Nas demais atividades, a Portaria orienta repouso no domingo preferencialmente "
    "pelo menos uma vez a cada quatro semanas. Aplique o critério mais protetivo pertinente. Folgar toda segunda "
    "e quarta preserva a quantidade semanal de folgas, mas não resolve a frequência dominical. Trabalhar todos "
    "os domingos em caráter recorrente não é um modelo geral previsto pelo simulador."
)

REMUNERACAO = (
    "Horas que excedem a jornada normal exigem apuração de hora extra, com adicional de pelo menos 50%, "
    "observada a compensação válida e eventuais percentuais coletivos superiores. Trabalhar um sábado "
    "ou domingo da jornada ordinária, por si só, não gera hora extra. O trabalho em feriado ou repouso "
    "sem compensação tem tratamento de dobra, distinto do adicional de hora extra. Para trabalho em dia "
    "de repouso, a regra geral da Portaria prevê compensação na mesma semana. O pagamento em dobro "
    "não dispensa o repouso obrigatório. A dobra por feriado ou repouso não compensado já existia sob a Lei nº 605/1949."
)

EXEMPLO = (
    "Se a pessoa folgou na segunda e quinta e trabalhou na sexta, sábado e domingo, primeiro confirme se a "
    "sexta é feriado local e se o trabalho estava autorizado. Sábado e domingo podem fazer parte da jornada "
    "regular se forem respeitados horas, intervalos e rodízio. Trabalhar de sexta até segunda forma quatro "
    "dias seguidos. Folgar na terça e quinta seguintes pode satisfazer os repousos daquela outra semana, "
    "mas não compensa automaticamente o feriado nem eventual repouso trabalhado. Verifique uma folga "
    "compensatória cabível e registrada ou a remuneração devida pela sexta."
)

DIREITOS_DEVERES = (
    ("Empregado", "Direito ao salário preservado, aos descansos e intervalos e à remuneração ou compensação válida. "
     "Deve observar a escala regularmente comunicada, registrar a jornada efetiva quando aplicável e informar divergências."),
    ("Empregador", "Organiza e comunica a escala, verifica autorização e norma coletiva, mantém o revezamento "
     "mensal de domingos quando exigido, controla a jornada nos casos previstos e concede ou remunera "
     "corretamente repousos, feriados e horas excedentes."),
)
