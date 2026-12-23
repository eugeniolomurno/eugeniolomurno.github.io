# -*- coding: utf-8 -*-
"""CV allineato al sito: palette del sito, conteggi a destra dei titoli di sezione,
didattica e supervisioni rigenerate da data.py.

I numeri non si scrivono a mano da nessuna parte: o vengono da data.py o vengono contati
dai file .tex delle pubblicazioni. Se un dato cambia li, cambia qui.
"""
import os, re, shutil, subprocess, glob, html as _html
import data as D
from traduzioni import apply_tr

import os as _os
# Percorsi ricavati dalla posizione di questo file: il generatore funziona
# ovunque sia il repository, senza percorsi assoluti da aggiornare a mano.
_HERE = _os.path.dirname(_os.path.abspath(__file__))
ROOT = _os.path.dirname(_HERE)                     # la radice del sito

SRC = _os.path.join(ROOT, "curriculum_vitae")
OUT = _os.path.join(_os.path.dirname(ROOT), "_build_cv")

# esattamente i colori del sito in modalita chiara
PAL = {"accent": "98461F", "dark": "17150F", "gray": "4E463B",
       "light": "8C8272", "page": "FFFDF8"}

# ---------------------------------------------------------------- utilita

def tex(s):
    """Da stringa del sito a stringa LaTeX: via i tag, via le entita, via i caratteri attivi."""
    if isinstance(s, dict):
        raise TypeError("passa prima la lingua")
    s = re.sub(r"<[^>]+>", "", s)
    # decodifica di tutte le entita, non di una lista scelta a mano: &rsquo; e &ldquo;
    # erano sfuggiti alla lista e finivano stampati alla lettera nel PDF
    s = _html.unescape(s)
    s = s.replace("\\", r"\textbackslash{}")
    for ch in "&%$#_{}":
        s = s.replace(ch, "\\" + ch)
    s = s.replace("~", r"\textasciitilde{}").replace("^", r"\textasciicircum{}")
    for a, b in (("—", "---"), ("–", "--"), ("−", "--"), ("·", r"\textperiodcentered{}"),
                 ("×", r"\texttimes{}"), ("’", "'"), ("‘", "`"),
                 ("“", "``"), ("”", "''"), ("…", r"\ldots{}")):
        s = s.replace(a, b)
    return s


VOCALI = "aeiouàèéìòù"
# Come puo cominciare una sillaba italiana: consonante semplice, muta + liquida, digrammi,
# s impura. Il gruppo di consonanti tra due vocali si divide lasciando a destra il piu
# lungo di questi: con-trol-lato, si-stemi, tec-niche.
ATTACCO = re.compile(r"s?(?:[bcdfgptv][lr]|ch[lr]?|gh[lr]?)|gn|gl|sc|s[bcdfgmnpqtv]|qu|[bcdfglmnpqrstvz]")


def sillaba(s):
    r"""Segna con \- dove le parole italiane possono andare a capo.

    Fatto qui e non con babel perche i trattini italiani stanno in un pacchetto in piu
    (texlive-lang-italian), e senza quello LaTeX userebbe in silenzio le regole inglesi.
    Almeno due lettere prima del trattino e tre dopo. Le parole straniere restano intere:
    si riconoscono dalla consonante finale e da lettere o gruppi che l'italiano non ha.
    Va data la stringa gia passata da tex(), mai un indirizzo.
    """
    def parola(m):
        w = m.group(0)
        b = w.lower()
        if (b[-1] not in VOCALI or re.search(r"[jkwxy]|ct|th|ph|sh|pt|ck", b)
                or re.search(r"[A-Z]", w[1:])):
            return w
        punti = []
        for c in re.finditer(r"(?<=[%s])[^%s]+(?=[%s])" % (VOCALI, VOCALI, VOCALI), b):
            g = c.group(0)
            punti.append(c.start() + next((i for i in range(len(g)) if ATTACCO.fullmatch(g[i:])), 0))
        for p in reversed(punti):
            if p >= 2 and len(w) - p >= 3:
                w = w[:p] + r"\-" + w[p:]
        return w
    return re.sub(r"(?<![\\\w])[A-Za-zÀ-ÿ]{5,}(?!\w)", parola, s)


def L(d, lang):
    return d[lang] if isinstance(d, dict) else d


# ---------------------------------------------------------------- conteggi

def count_pubs(path):
    """Divide il file per voci e legge lo Status di ciascuna: i grep sulle righe
    contano le occorrenze, non le voci, e le due cose non coincidono."""
    src = open(path, encoding="utf-8").read()
    blocks = src.split(r"\cventry")[1:]
    tot = len(blocks)
    review = sum(1 for b in blocks if re.search(r"Status:\s*Under\s+review", b, re.I))
    return tot, review


def counts():
    j_tot, j_rev = count_pubs(os.path.join(SRC, "resume", "journalpublications.tex"))
    c_tot, c_rev = count_pubs(os.path.join(SRC, "resume", "conferencepublications.tex"))
    comp = len(open(os.path.join(SRC, "resume", "competitions.tex"),
                    encoding="utf-8").read().split(r"\cventry")) - 1
    return {"j_tot": j_tot, "j_rev": j_rev, "c_tot": c_tot, "c_rev": c_rev, "comp": comp}


# ---------------------------------------------------------------- struttura

# Ordine e titoli delle sezioni, allineati a quelli del sito. Le voci che il sito non
# ha (Tesi proprie, Competizioni, e la separazione rivista/conferenza al posto di una
# sola "Selected Publications") restano: sul CV le informazioni aggiuntive vanno tenute.
SECTIONS = [
    # About, Sintesi, Formazione ed Esperienza sono la prima pagina, a colonne:
    # non sono piu sezioni del flusso. Le tesi proprie stanno sotto il titolo di studio
    # cui appartengono, quindi la sezione Theses non serve piu.
    ("journalpublications",       {"en": "Journal Publications", "it": "Pubblicazioni su rivista"}),
    ("conferencepublications",    {"en": "Conference and Workshop Publications",
                                   "it": "Pubblicazioni a conferenze e workshop"}),
    ("preprints",                 {"en": "Preprints", "it": "Preprint"}),                   # solo CV
    ("awards_and_prizes",         {"en": "Awards and Achievements", "it": "Riconoscimenti"}),
    ("projects",                  {"en": "Projects", "it": "Progetti"}),
    ("tutoring",                  {"en": "Teaching Activities", "it": "Attività didattiche"}),
    ("supervision",               {"en": "Supervisions", "it": "Supervisioni"}),
    ("competitions",              {"en": "Competitions", "it": "Competizioni"}),            # solo CV
]

EDU_TITLE = {"en": "Experience and Education", "it": "Esperienza e formazione"}
SECT = {k: v for k, v in SECTIONS if v}


def notes(k):
    """Nessuna annotazione a destra dei titoli: i conteggi erano ridondanti rispetto
    agli elenchi che introducono. La funzione resta perche i numeri sono derivati e
    rimetterli e una riga."""
    return {}


def _notes_unused(k):
    """Annotazione a destra di ogni titolo di sezione, per file, nelle due lingue."""
    uni = sum(1 for t in D.TEACHING if t["kind"] in ("bsc", "msc", "phd", "techcamp"))
    corp = sum(1 for t in D.TEACHING if t["kind"] == "corporate")
    return {
        "about": {"en": "", "it": ""},
        "research": {"en": "%d areas" % len(D.INTERESTS),
                     "it": "%d aree" % len(D.INTERESTS)},
        "education": {"en": "", "it": ""},
        "thesis": {"en": "PhD cum laude", "it": "dottorato con lode"},
        "journalpublications": {
            "en": "%d entries \\textperiodcentered{} %d under review" % (k["j_tot"], k["j_rev"]),
            "it": "%d voci \\textperiodcentered{} %d in revisione" % (k["j_tot"], k["j_rev"])},
        "conferencepublications": {
            "en": "%d entries \\textperiodcentered{} %d under review" % (k["c_tot"], k["c_rev"]),
            "it": "%d voci \\textperiodcentered{} %d in revisione" % (k["c_tot"], k["c_rev"])},
        "awards_and_prizes": {"en": "", "it": ""},
        "projects": {
            "en": "%d projects \\textperiodcentered{} AI lead in all" % len(D.PROJECTS),
            "it": "%d progetti \\textperiodcentered{} responsabile IA in tutti" % len(D.PROJECTS)},
        "tutoring": {
            "en": "%d courses \\textperiodcentered{} %d university / %d corporate "
                  "\\textperiodcentered{} %d hours" % (len(D.TEACHING), uni, corp, D.TEACHING_HOURS),
            "it": "%d corsi \\textperiodcentered{} %d universitari / %d aziendali "
                  "\\textperiodcentered{} %d ore" % (len(D.TEACHING), uni, corp, D.TEACHING_HOURS)},
        "supervision": {
            "en": "%d MSc \\textperiodcentered{} %d PhD \\textperiodcentered{} co-advisor in all"
                  % (len(D.SUPERVISION), len(D.PHD_SUPERVISION)),
            "it": "%d magistrali \\textperiodcentered{} %d dottorati \\textperiodcentered{} "
                  "co-relatore in tutte" % (len(D.SUPERVISION), len(D.PHD_SUPERVISION))},
        "competitions": {"en": "%d entries" % k["comp"], "it": "%d voci" % k["comp"]},
    }


# ---------------------------------------------------------------- preambolo

BASE, RATIO = 9.0, 4 / 3


def step(k):
    """Corpo del passo k sulla quarta giusta gia usata dal documento (9 - 12 - 16)."""
    return "%.1fpt" % (BASE * RATIO ** k)


_ICON = {"scholar": r"\aiGoogleScholar", "scopus": r"\aiScopus",
         "github": r"\faGithub", "linkedin": r"\faLinkedin", "instagram": r"\faInstagram"}


def header(lang):
    """Nome su una riga sopra il filetto; email e marchi sotto.

    L'email sta a sinistra e i cinque marchi a destra, sulla stessa linea. Busta e
    indirizzo sono piu piccoli dei marchi, e il testo e rialzato: appoggiandolo alla
    stessa linea di base della busta sembrava piu basso, perche il suo occhio medio e
    meta di quello del simbolo.
    """
    first, last = D.PROFILE["name"].split(" ", 1)
    mail = D.PROFILE["email"]
    marks = "".join(
        r"\ic{%s}{2.0em}{%s}{%s}" % (step(2), _ICON[ic], url.replace("&", r"\&"))
        for _lab, url, ic in D.PROFILE["links"])
    return r"""
\vspace*{5mm}   %% il titolo scende un poco dal margine; con 9mm la prima pagina inglese trabocca
\begingroup\raggedright
  {\fontsize{%(ls)s}{1em}\headerfont\mdseries\color{graytext}%(first)s\;}%%
  {\fontsize{%(ls)s}{1em}\headerfont\bfseries\color{awesome}%(last)s}%%
  {\fontsize{%(ls)s}{1em}\headerfont\mdseries\color{graytext}, PhD}
\endgroup
\par\vspace{3.0mm}{\color{awesome}\hrule height 1.1pt}\vspace{3.2mm}

\noindent\begin{minipage}[c]{0.64\textwidth}\raggedright
  \href{mailto:%(mail)s}{{\fontsize{%(is)s}{1em}\selectfont\textcolor{awesome}{\faEnvelopeO}}%%
    \hspace{0.40em}\raisebox{0.10em}{\fontsize{%(ms)s}{1em}\bodyfont\color{darktext}%(mail)s}}%%
  \hspace{1.0em}%%
  \href{https://%(site)s}{{\fontsize{%(is)s}{1em}\selectfont\textcolor{awesome}{\faGlobe}}%%
    \hspace{0.40em}\raisebox{0.10em}{\fontsize{%(ms)s}{1em}\bodyfont\color{darktext}%(site)s}}
\end{minipage}\hfill
%%%% cinque scatole da 32pt non stavano in 0.28 della riga e l'ultimo marchio sporgeva dal
%%%% margine. Lo spazio negativo toglie il bianco a destra del glifo dentro la sua scatola.
\begin{minipage}[c]{0.34\textwidth}\raggedleft
  %(marks)s\hspace*{-9pt}
\end{minipage}

%%%% numero di pagina in basso a destra: corrente su totale.
%%%% \pageref* invece di \pageref: la versione non stellata crea un collegamento e
%%%% hyperref colora il totale d'accento, lasciando i due numeri di colore diverso.
\makecvfooter{}{}{\thepage\;/\;\pageref*{LastPage}}
""" % {"ls": step(3), "is": "14pt", "ms": "10.5pt", "first": first, "last": last,
       "mail": mail, "site": D.PROFILE["site"], "marks": marks}


PREAMBLE = r"""
\usepackage{needspace}

%% Metadati del PDF: senza, un motore di ricerca mostra il nome del file al posto
%% del titolo, e il documento non risulta attribuito a nessuno.
\hypersetup{
  pdftitle={PDFTITLE},
  pdfauthor={Eugenio Lomurno},
  pdfsubject={PDFSUBJECT},
  pdfkeywords={generative deep learning, synthetic data, privacy-preserving machine
    learning, multimodal learning, neural architecture search, healthcare AI,
    Politecnico di Milano, AIRLab},
  pdflang={PDFLANG}
}
\usepackage{lastpage}   % per il totale delle pagine nel piede

% --- stessa tipografia della prima pagina su tutte le altre ---
% La classe usa \bodyfontlight in undici stili diversi e corpi fra 7 e 10 punti: la
% prima pagina era uniforme e le altre no. Qui si riscrivono tutti gli stili con due
% soli corpi, 9 per il testo e 7.5 per il maiuscoletto, e nessun peso chiaro.
\renewcommand*{\paragraphstyle}{\fontsize{9pt}{1.4em}\bodyfont\upshape\color{text}}
\renewcommand*{\entrytitlestyle}[1]{{\fontsize{9pt}{1.2em}\bodyfont\bfseries\color{darktext} #1}}
\renewcommand*{\entrypositionstyle}[1]{{\fontsize{7.5pt}{1em}\bodyfont\scshape\color{graytext} #1}}
\renewcommand*{\entrydatestyle}[1]{{\fontsize{9pt}{1em}\bodyfont\slshape\color{graytext} #1}}
\renewcommand*{\entrylocationstyle}[1]{{\fontsize{9pt}{1em}\bodyfont\slshape\color{awesome} #1}}
\renewcommand*{\descriptionstyle}[1]{{\fontsize{9pt}{1.22em}\bodyfont\upshape\color{text} #1}}
\renewcommand*{\subentrytitlestyle}[1]{{\fontsize{9pt}{1em}\bodyfont\mdseries\color{graytext} #1}}
\renewcommand*{\subentrypositionstyle}[1]{{\fontsize{7.5pt}{1em}\bodyfont\scshape\color{graytext} #1}}
\renewcommand*{\subentrydatestyle}[1]{{\fontsize{7.5pt}{1em}\bodyfont\slshape\color{graytext} #1}}
\renewcommand*{\subentrylocationstyle}[1]{{\fontsize{7.5pt}{1em}\bodyfont\slshape\color{awesome} #1}}
\renewcommand*{\subdescriptionstyle}[1]{{\fontsize{9pt}{1.22em}\bodyfont\upshape\color{text} #1}}
\renewcommand*{\honortitlestyle}[1]{{\fontsize{9pt}{1em}\bodyfont\color{graytext} #1}}
\renewcommand*{\honorpositionstyle}[1]{{\fontsize{9pt}{1em}\bodyfont\bfseries\color{darktext} #1}}
\renewcommand*{\honordatestyle}[1]{{\fontsize{9pt}{1em}\bodyfont\color{graytext} #1}}
\renewcommand*{\honorlocationstyle}[1]{{\fontsize{9pt}{1em}\bodyfont\slshape\color{awesome} #1}}
\renewcommand*{\skilltypestyle}[1]{{\fontsize{9pt}{1em}\bodyfont\bfseries\color{darktext} #1}}
\renewcommand*{\skillsetstyle}[1]{{\fontsize{9pt}{1em}\bodyfont\color{text} #1}}
% gli indirizzi nel carattere del testo: in monospazio sono un terzo carattere estraneo
\urlstyle{same}

% --- marchi accademici come grafica locale, non dal pacchetto academicons ---
% Misurando l'inchiostro a 400 dpi, i glifi academicons uscivano il 16% piu piccoli
% dei FontAwesome accanto. La correzione (1.0em di altezza, -0.13em di appoggio) vale
% solo per questi due PDF: se si usasse il pacchetto, la taratura andrebbe rifatta e
% dipenderebbe dalla versione installata. Cosi il risultato e lo stesso ovunque.
\RequirePackage{graphicx}
\newcommand*{\aiGoogleScholar}{\raisebox{-0.13em}{\includegraphics[height=1.0em]{ai-scholar.pdf}}}
\newcommand*{\aiScopus}{\raisebox{-0.13em}{\includegraphics[height=1.0em]{ai-scopus.pdf}}}
\newcommand*{\aiOrcid}{\textbullet}

% --- marchi dell'intestazione ---
% Ogni marchio in una scatola di larghezza fissa e centrata: i glifi hanno larghezze
% diverse e senza scatola il passo fra un'icona e l'altra sarebbe irregolare.
% #1 corpo, #2 larghezza, #3 glifo, #4 indirizzo
\newcommand{\ic}[4]{{\fontsize{#1}{1em}\selectfont
  \href{#4}{\makebox[#2][c]{\textcolor{awesome}{#3}}}}}

% --- titolo di sezione con annotazione a destra, sopra il filetto ---
% Il filetto passa sotto entrambi, a tutta larghezza: cosi il numero appartiene
% visibilmente alla sezione che introduce e non alla riga di testo che segue.
% \Needspace impedisce che un titolo resti da solo in fondo alla pagina: nove righe sono
% il titolo piu la prima voce, che non si spezza. Con la maiuscola: \needspace aggiunge
% uno spazio elastico prima del titolo, e TeX preferiva spezzare li anche quando la
% sezione ci stava. Restavano mezze vuote le pagine prima di Progetti e di Competizioni.
% \vphantom{gp}: la profondita del titolo e sempre quella di una lettera che scende. Senza,
% il filetto saliva di un millimetro sotto i titoli che non ne hanno, come Riconoscimenti.
\newcommand*{\sectionnotestyle}[1]{{\fontsize{7.5pt}{1em}\bodyfont\color{graytext} #1}}
\renewcommand{\cvsection}[2][]{%
  \Needspace{9\baselineskip}%
  \vspace{\acvSectionTopSkip}%
  \begingroup
  \sectionstyle{#2\vphantom{gp}}\hfill\sectionnotestyle{#1}%
  \par\vspace{1.1mm}%
  {\color{gray}\hrule height 0.9pt}%
  \endgroup
  \phantomsection
}

% --- righe di tutte le voci ---
% \leavevmode prima del colore: altrimenti la minipage [t] si aggancia al cambio di colore
% invece che alla prima riga, e titolo e data cadono sfalsati.
\newcommand*{\rigavoce}[2]{{\fontsize{9pt}{12.4pt}\bodyfont\leavevmode#1\strut#2\strut\par}}
\newcommand*{\rigatitolo}[1]{\rigavoce{\bfseries\color{darktext}}{#1}}
\newcommand*{\rigatesto}[1]{\rigavoce{\color{text}}{#1}}
\newcommand*{\rigagrigia}[1]{\rigavoce{\color{graytext}}{#1}}
\newcommand*{\rigaanno}[1]{\rigavoce{\bfseries\color{awesome}}{#1}}
% Il punto fra due dati e uno spazio elastico riempito: se la riga va a capo li, sparisce.
% \kern0pt: \textbf toglierebbe uno spazio lasciato per ultimo, e con lui il punto.
\newcommand*{\puntino}{{\setbox2=\hbox{\enspace\textperiodcentered\enspace}%
  \cleaders\copy2\hskip\wd2\kern0pt}}

% --- voci con la data a destra: le scrive sezione_tex() ---
% Due colonne separate: nessuna riga di testo passa sotto la data.
% #1 righe a destra (gli anni, e sotto l'eventuale collegamento), #2 testo
\newcommand*{\rigaanni}[1]{\rigavoce{\slshape\color{graytext}}{\mbox{#1}}}
\newcommand{\vocedata}[2]{%
  \noindent
  \begin{minipage}[t]{\dimexpr\linewidth-2.6cm\relax}\raggedright #2\end{minipage}\hfill
  \begin{minipage}[t]{2.4cm}\raggedleft #1\end{minipage}\par}
% Titoletto di un gruppo di voci, con un filetto e il numero di voci in fondo.
% \Needspace: non resta da solo a fine pagina.
\newcommand{\titologruppo}[2]{%
  \Needspace{5\baselineskip}%
  \noindent{\fontsize{9pt}{12.4pt}\bodyfont\leavevmode\bfseries\color{awesome}\strut#1\enspace
    \color{lighttext}\leaders\hrule height 2.9pt depth -2.5pt\hfill\kern0pt\enspace
    {\fontsize{7.5pt}{9pt}\bodyfont\mdseries\color{graytext}#2}\par}%
  \nopagebreak\vspace{1.2mm}}

% --- pubblicazioni: anno a sinistra, filo continuo, un punto per articolo ---
% Le scrive pubblicazioni_tex().
\RequirePackage{refcount}
% L'anno si scrive una volta; di nuovo solo se il gruppo continua in un'altra pagina.
% #1 etichetta di questa voce, #2 della precedente, #3 anno
\newcommand*{\annocontinua}[3]{%
  \ifnum\getpagerefnumber{#1}=\getpagerefnumber{#2}\relax\rigagrigia{~}\else\rigaanno{#3}\fi}
% #1 anno, #2 testo, #3 di quanto il filo prosegue sotto la voce, #4 etichetta
\newsavebox{\boxvoce}\newsavebox{\boxfilo}
\newcommand{\vocefilo}[4]{%
  \noindent
  \sbox{\boxvoce}{\begin{minipage}[t]{\dimexpr\linewidth-1.6cm\relax}\raggedright #2\end{minipage}}%
  \sbox{\boxfilo}{\color{awesome!45!pagebg}\vrule width 0.6pt height\ht\boxvoce
    depth\dimexpr\dp\boxvoce+#3\relax}%
  \dp\boxfilo=\dp\boxvoce\relax
  \begin{minipage}[t]{1.0cm}\raggedleft #1\end{minipage}%
  \hspace{0.3cm}\usebox{\boxfilo}\kern-0.3pt
  \hbox to 0pt{\hss\raisebox{-1.9pt}[0pt][0pt]{%
    \fontsize{14pt}{14pt}\bodyfont\textcolor{awesome}{\textbullet}}\hss}%
  \hfill\usebox{\boxvoce}\label{#4}\par}

% --- righe della sintesi ---
% Prima erano \cventry{\empty}{...} con un \vspace{-7mm} di compensazione: la prima riga
% ereditava lo spazio d'apertura di cventries e restava piu staccata delle altre.
% Come paragrafi normali la spaziatura e una sola, dichiarata qui.
\newcommand{\overviewline}[2]{%
  \par\noindent{\fontsize{9.2pt}{1.4em}\bodyfont\color{graytext}#1}\enskip
  {\fontsize{9.2pt}{1.4em}\bodyfont\bfseries\color{darktext}#2}\par\vspace{1.3mm}}
\let\overviewlast\overviewline
"""


def overview(lang):
    uni = sum(1 for t in D.TEACHING if t["kind"] in ("bsc", "msc", "phd", "techcamp"))
    corp = sum(1 for t in D.TEACHING if t["kind"] == "corporate")
    g = {"en": dict(sec="Overview", when="August 2026", h="h-index (Scholar/Scopus):",
                    cit="Citations (Scholar):", pub="Publications:", pro="Projects:",
                    aw="Awards:", co="Courses:", th="(Co-)supervised theses:",
                    u="university", c="corporate", lead="AI lead role in all five",
                    a1="Leonardo Fibonacci Best Paper Award; PhD thesis \\emph{cum laude}",
                    hh="teaching hours", msc="MSc", phd="PhD"),
         "it": dict(sec="Sintesi", when="agosto 2026", h="h-index (Scholar/Scopus):",
                    cit="Citazioni (Scholar):", pub="Pubblicazioni:", pro="Progetti:",
                    aw="Riconoscimenti:", co="Corsi:", th="Tesi (co-)seguite:",
                    u="universitari", c="aziendali", lead="ruolo di lead IA in tutti e cinque",
                    a1="Leonardo Fibonacci Best Paper Award; tesi di dottorato \\emph{con lode}",
                    hh="ore di didattica", msc="magistrali", phd="dottorati")}[lang]
    acr = ", ".join(p["acro"] for p in D.PROJECTS)
    return (r"""\vspace{5mm}
\cvsection{%(sec)s}
\vspace{2mm}
\begingroup\setlength{\parskip}{0pt}\setlength{\parindent}{0pt}
  \overviewline{%(h)s}{12/9}
  \overviewline{%(cit)s}{330}
  \overviewline{%(pub)s}{30 (13 A+ / Q1)}
  \overviewline{%(pro)s}{%(np)d (%(acr)s) --- %(lead)s}
  \overviewline{%(aw)s}{%(a1)s}
  \overviewline{%(co)s}{%(nt)d --- %(uni)d %(u)s, %(corp)d %(c)s, %(hrs)d %(hh)s}
  \overviewlast{%(th)s}{%(nm)d %(msc)s, %(nd)d %(phd)s}
\endgroup
""" % dict(g, np=len(D.PROJECTS), acr=acr, nt=len(D.TEACHING), uni=uni, corp=corp,
           hrs=D.TEACHING_HOURS, nm=len(D.SUPERVISION), nd=len(D.PHD_SUPERVISION)))


# ---------------------------------------------------------------- voci con la data a destra

# Spazio fra il titolo di sezione e la prima voce, e in fondo alla sezione: gli stessi in
# tutto il CV. Poi quello fra un gruppo e l'altro.
SEZ_SOPRA, SEZ_SOTTO, GRUPPO_FRA = "5.18mm", "0.88mm", "3.6mm"

# Come si dividono i corsi: tipi di data.py e titoletto del gruppo.
CORSI = [(("bsc", "msc", "phd"), {"en": "University courses", "it": "Corsi universitari"}),
         (("techcamp",), {"en": "Summer school", "it": "Summer school"}),
         (("corporate",), {"en": "Corporate courses", "it": "Corsi aziendali"})]
LIVELLO = {"bsc": {"en": "BSc course", "it": "corso triennale"},
           "msc": {"en": "MSc course", "it": "corso magistrale"},
           "phd": {"en": "PhD course", "it": "corso di dottorato"}}


def _link(url, testo):
    """Un collegamento in rame che non si spezza a fine riga."""
    for ch in "%&#_":
        url = url.replace(ch, "\\" + ch)
    return r"\mbox{\href{%s}{\textcolor{awesome}{%s}}}" % (url, testo.replace("_", r"\_"))


def _rimando(url):
    """Il collegamento con un testo che si legge anche su carta. Di un indirizzo lungo si
    scrive solo il sito, cosi la riga non va a capo; il clic porta comunque alla pagina."""
    if "doi.org/" in url:
        return _link(url, "DOI: " + url.split("doi.org/")[1])
    if "arxiv.org/abs/" in url:
        return _link(url, "arXiv:" + url.split("/abs/")[1])
    testo = re.sub(r"^https?://(www\.)?", "", url).rstrip("/")
    return _link(url, testo if len(testo) <= 40 else testo.split("/")[0])


# Chi conserva la pagina: il nome si legge anche su carta, "link" non diceva niente.
FONTI = (("politesi.polimi.it", "POLITesi"), ("diva-portal.org", "DiVA"),
         ("kaggle.com", "Kaggle"), ("deib.polimi.it", "DEIB"))


def _fonte(url):
    """Il collegamento di una tesi o di una competizione, da mettere sotto gli anni."""
    if not url:
        return ""
    for sito, nome in FONTI:
        if sito in url:
            return _link(url, nome)
    raise ValueError("manca in FONTI il nome del sito: %s" % url)


def _lega(titolo):
    """L'ultima parola corta resta con la precedente: "Farming 4.0" non si divide."""
    return re.sub(r" (\S{1,4})$", r"~\1", titolo.strip())


def _anni(data, lang):
    """Solo gli anni: "February 2026 - In progress" diventa "2026 -- present"."""
    a = [re.search(r"\d{4}", x) for x in re.split(r"\s+-{1,3}\s+", data.strip())]
    a = [m.group(0) if m else {"en": "present", "it": "in corso"}[lang] for m in a]
    return a[0] if a[0] == a[-1] else "%s -- %s" % (a[0], a[-1])


def sezione_tex(titolo, gruppi, fra="3.0mm"):
    """Una sezione di voci con il testo a sinistra e gli anni a destra.

    gruppi e una lista di (titoletto o "", nota a destra del titoletto, voci); una voce e
    (anni, titolo, righe), e ogni riga e la lista dei dati da separare con un punto. Un
    quarto dato, se c'e, e il collegamento da mettere sotto gli anni."""
    o = [titolo,
         r"\begingroup\setlength{\parskip}{0pt}\setlength{\parindent}{0pt}\hyphenpenalty=10000",
         r"\par\nopagebreak\vspace{%s}" % SEZ_SOPRA]
    for i, (gruppo, nota, voci) in enumerate(gruppi):
        if i:
            o.append(r"\vspace{%s}" % GRUPPO_FRA)
        if gruppo:
            o.append(r"\titologruppo{%s}{%s}" % (gruppo, nota))
        for j, (anni, tit, righe, *lato) in enumerate(voci):
            if j:
                o.append(r"\vspace{%s}" % fra)
            destra = r"\rigaanni{%s}" % anni + "".join(r"\rigagrigia{%s}" % x for x in lato if x)
            o += [r"\vocedata{%s}{%%" % destra, r"  \rigatitolo{%s}" % _lega(tit)]
            o += [r"  \rigagrigia{%s}" % r"\puntino{}".join(r) for r in righe if r]
            o[-1] += "}"
    return "\n".join(o + [r"\vspace{%s}\endgroup" % SEZ_SOTTO, ""])


def voci_tex(t, nome, lang):
    """Progetti, riconoscimenti e competizioni, dai loro .tex al formato di sezione_tex.

    I mesi e i luoghi restano nei .tex ma non si stampano."""
    t = "\n".join(r for r in t.split("\n") if not r.lstrip().startswith("%"))
    voci = []
    for blk in t.split(r"\cventry")[1:]:
        sotto, titolo, _luogo, data, corpo = _fields(blk, 5)
        dati, lato = [], ""
        for it in corpo.split(r"\item")[1:]:
            it = _fields(it, 1)[0].strip()
            url = re.search(r"\\url\{([^}]*)\}", it)
            if url and nome == "competitions":          # come nelle tesi, sotto l'anno
                lato = _fonte(url.group(1))
                continue
            it = re.sub(r"^(Framework|Ambito):\s*", "", it)
            # etichetta corta: con quella lunga il titolo della tesi non sta su una riga
            it = re.sub(r"^PhD Thesis:", "Thesis:", re.sub(r"^Tesi di dottorato:", "Tesi:", it))
            dati.append(_rimando(url.group(1)) if url else it)
        if nome == "projects":                          # il ruolo da solo, poi tutto il resto
            righe = [dati[:1], dati[1:]]
        elif nome == "awards_and_prizes":
            righe = [[x] for x in dati]
        else:
            righe = [dati]
        voci.append((_anni(data, lang), titolo, [[sotto]] + righe, lato))
    return sezione_tex(re.search(r"\\cvsection(\[[^\]]*\])?\{[^{}]*\}", t).group(0),
                       [("", "", voci)])


# ---------------------------------------------------------------- sezioni rigenerate

CITY = {"en": "Milan, Italy", "it": "Milano, Italia"}


def tutoring_tex(lang):
    """Didattica generata da data.py, divisa per tipo di corso.

    Due righe sotto il titolo, ognuna una frase sola e senza punti in mezzo: dove, e cosa
    ho fatto. Le ore sono il dato che il conteggio complessivo somma."""
    con, e, ore = {"en": ("with", "and", "teaching hours"),
                   "it": ("con", "e", "ore di didattica")}[lang]
    corso, corsi = {"en": ("course", "courses"), "it": ("corso", "corsi")}[lang]
    gruppi = []
    for tipi, titolo in CORSI:
        voci = []
        for t in D.TEACHING:
            if t["kind"] not in tipi:
                continue
            # la barra separava due nomi di ente: fra due nomi ci va una virgola
            dove = tex(t["org"].replace("&amp;", "&")).replace(" | ", ", ")
            if t["kind"] in LIVELLO:                    # gli altri lo dicono gia nel titoletto
                dove += ", " + LIVELLO[t["kind"]][lang]
            ruolo = tex(L(D.VOC[t["role"]], lang))
            if t.get("prof"):                           # "e" fra due nomi: la virgola separa i dati
                nomi = [re.sub(r"\. ", ".~", tex(n)) for n in t["prof"].split(", ")]
                ruolo += " %s %s" % (con, (" %s " % e).join(nomi))
            ed = t["editions"]
            fatto = "%s, %d %s, %d %s" % (
                ruolo, ed, tex(L(D.VOC["editions" if ed > 1 else "edition"], lang)).lower(), t["hours"], ore)
            voci.append((_anni(tex(_period(t, lang)), lang), tex(t["course"]), [[dove], [fatto]]))
        if voci:
            gruppi.append((titolo[lang], "%d %s" % (len(voci), corso if len(voci) == 1 else corsi), voci))
    if sum(len(g[2]) for g in gruppi) != len(D.TEACHING):
        raise ValueError("un corso ha un tipo che non sta in nessun gruppo di CORSI")
    return sezione_tex(r"\cvsection{%s}" % tex(L(SECT["tutoring"], lang)), gruppi)


def _period(t, lang):
    pres = {"en": "present", "it": "in corso"}[lang]
    if t.get("ongoing"):
        return "%s -- %s" % (t["from"], pres)
    return t["from"] if str(t.get("to", t["from"])) == str(t["from"]) else \
        "%s -- %s" % (t["from"], t["to"])


def about_tex(lang):
    """About giustificato a tutta larghezza, peso normale, interlinea ampia.

    Sillabazione attiva solo in inglese: i pattern italiani non sono installati e
    applicare quelli inglesi a un testo italiano produce a capo scorretti. Senza
    sillabazione la giustificazione allarga gli spazi fra le parole, che a questa
    misura resta accettabile; con i pattern sbagliati si spezzerebbero le parole male.
    """
    # Lo stesso testo del sito, da data.py, con i collegamenti conservati: un PDF si
    # legge quasi sempre a schermo, e i nomi dei progetti sono il punto naturale da cui
    # arrivare alle loro pagine. Gli <a href> diventano \href prima che tex() tolga i tag.
    def links(s):
        parts, out = re.split(r"<a\s+href='([^']+)'[^>]*>(.*?)</a>", s), []
        for i in range(0, len(parts), 3):
            out.append(sillaba(tex(parts[i])) if lang != "en" else tex(parts[i]))
            if i + 2 < len(parts):
                out.append(r"\href{%s}{%s}" % (parts[i + 1], tex(parts[i + 2])))
        return "".join(out)

    paras = [links(p) for p in D.PROFILE["bio"][lang]]

    o = [r"\begingroup\setlength{\parskip}{0pt}\setlength{\parindent}{0pt}"]
    if lang != "en":
        # \language=255: nessuna regola automatica, che sarebbe inglese. Si va a capo solo
        # nei punti segnati da sillaba().
        # \exhyphenpenalty: AI-SPRINT non si spezza sul suo trattino.
        # \frenchspacing: in italiano dopo il punto lo spazio e uno solo.
        # \emergencystretch concede stiramento supplementare solo alle righe che non si
        # sistemano altrimenti, invece di allentare tutto il paragrafo come farebbe \sloppy.
        o.append(r"\language=255 \exhyphenpenalty=10000 \frenchspacing \emergencystretch=1em")
    for p in paras:
        o.append(r"  {\fontsize{9pt}{1.5em}\bodyfont\color{darktext}%s\par}\vspace{2.1mm}" % p)
    o += [r"\endgroup", ""]
    return "\n".join(o)


def airlab_tex(lang):
    """Le voci AIRLab in cima a Experience, prese da data.py come sul sito.

    education.tex non e generato da data.py - contiene dettagli che data.py non ha,
    come i mesi e le specializzazioni - quindi le due voci nuove vanno inserite qui,
    non riscrivendo il file: riscriverlo perderebbe quei dettagli.
    """
    out = []
    for e in D.EDUCATION:
        if "AIRLab" not in e["degree"]["en"]:
            continue
        out += [r"  \cventry",
                "    {\\textbf{%s}}" % tex(e["inst"]),
                "    {%s}" % tex(L(e["degree"], lang)),
                "    {%s}" % CITY[lang],
                "    {%s}" % tex(D.period_of(e["period"], lang)),
                "    {}",
                r"    \vspace{2mm}"]
    return "\n".join(out)


def research_tex(lang):
    """Interessi di ricerca: la sezione che il sito ha e il CV no. Stessi sei testi."""
    # Non \cventry: quella macro riserva lo spazio di luogo e date anche quando sono
    # vuoti, e sei voci con due campi vuoti ciascuna sprecavano mezza pagina.
    o = [r"\cvsection{%s}" % tex(L(SECT["research"], lang)),
         r"\vspace{2mm}",
         r"\begingroup\setlength{\parskip}{0pt}\setlength{\parindent}{0pt}"]
    for it in D.INTERESTS:
        o += [r"  \entrytitlestyle{%s}\par\vspace{0.6mm}" % tex(L(it["t"], lang)),
              r"  \descriptionstyle{%s}\par\vspace{2.4mm}" % tex(L(it["d"], lang))]
    o += [r"\endgroup", ""]
    return "\n".join(o)


def supervision_tex(lang):
    """Supervisioni generate da data.py: dottorati prima, poi magistrali.

    Tipo di tesi e ruolo stanno nel titoletto del gruppo: ripetuti su ogni voce erano
    la stessa riga scritta ventisette volte."""
    lab = {"en": ("PhD theses, co-advisor", "MSc theses, co-advisor"),
           "it": ("Tesi di dottorato, co-relatore", "Tesi magistrali, co-relatore")}[lang]
    una, tante = {"en": ("thesis", "theses"), "it": ("tesi", "tesi")}[lang]
    gruppi = []
    for titolo, tesi in zip(lab, (D.PHD_SUPERVISION, D.SUPERVISION)):
        voci = [(_anni(tex(D.period_of(period, lang)), lang), tex(title),
                 [[tex(student), tex(kw)]], _fonte(url))
                for title, student, period, url, kw in tesi]
        if voci:
            gruppi.append((titolo, "%d %s" % (len(voci), una if len(voci) == 1 else tante), voci))
    return sezione_tex(r"\cvsection{%s}" % tex(L(SECT["supervision"], lang)), gruppi, "2.4mm")



def about_body(lang):
    """Il testo di About. Il titolo lo mette page1_block, per colorarlo come gli altri."""
    return about_tex(lang)


# ================================================================ prima pagina
# Due coppie di colonne: About | Sintesi, poi Formazione | Esperienza.
# Quattro corpi soli: 16 titoli, 12 cifre, 9 testo, 7.5 maiuscoletto. Nessun peso chiaro.

UNI = sum(1 for t in D.TEACHING if t["kind"] in ("bsc", "msc", "phd", "techcamp"))
CORP = sum(1 for t in D.TEACHING if t["kind"] == "corporate")
NTH = len(D.SUPERVISION) + len(D.PHD_SUPERVISION)
FS_TITLE, FS_SMALL, FS_INST = "9pt", "9pt", "7.5pt"
EDU2_TITLE = {"en": "Education", "it": "Formazione"}
EXP_TITLE = {"en": "Experience", "it": "Esperienza"}
ABOUT_TITLE = {"en": "About", "it": "Chi sono"}
THESIS_LAB = {"en": "Thesis", "it": "Tesi"}
SUP_LAB = {"en": "Supervisor", "it": "Relatore"}
DEG_IT = {"phd": "Dottorato in Information Technology (con lode)",
          "msc": "Laurea magistrale in Ingegneria Informatica",
          "bsc": "Laurea triennale in Ingegneria dell'Informazione"}
DEG_EN = {"phd": "PhD in Information Technology (cum laude)",
          "msc": "MSc in Computer Science and Engineering",
          "bsc": "BSc in Information Engineering"}
_ICO = {"scholar": r"\aiGoogleScholar", "scopus": r"\aiScopus"}


def _m(i, lang):
    """Cella i delle metriche del sito: cifra, etichetta, sottotitolo."""
    m = D.METRICS[i]
    return (tex(str(m["v"]) + m.get("suf", "")), tex(m["l"][lang]), tex(m["s"][lang]))


def rows(lang):
    """(cifra, etichetta, dettaglio). Tre righe vengono dal sito senza ritocchi
    - Pubblicazioni, Citazioni, Didattica - le altre restano quelle del CV."""
    sup = {"en": ("Supervised Theses",
                  "%d MSc, %d PhD" % (len(D.SUPERVISION), len(D.PHD_SUPERVISION))),
           "it": ("Tesi seguite",
                  "%d magistrali, %d dottorati"
                  % (len(D.SUPERVISION), len(D.PHD_SUPERVISION)))}[lang]
    proj = {"en": "Research Projects", "it": "Progetti di ricerca"}[lang]
    return [
        _m(0, lang),                                   # h-index 12 / 9
        _m(1, lang),                                   # Citazioni 330+
        _m(2, lang),                                   # Pubblicazioni 30 / 13
        ("%d" % len(D.PROJECTS), proj, ""),            # senza elenco degli acronimi
        _m(4, lang),                                   # Didattica 14 / 420+
        ("%d" % NTH, sup[0], sup[1]),
    ]


def awards_list(lang):
    """I riconoscimenti come elenco con la stella in accento, come sul sito.

    Il sito usa il carattere U+2605, che pero non esiste ne in Roboto ne in Source
    Sans: verificato sul cmap dei font. Si usa la stella di FontAwesome, che e nel
    repo e quindi disegna lo stesso glifo su qualunque macchina.
    """
    o = []
    for aw in D.AWARDS:
        o.append(r"{\fontsize{" + FS_SMALL + r"}{1.3em}\bodyfont\color{darktext}"
                 r"\textcolor{awesome}{\faStar}\hspace{0.45em}%s}\par\vspace{1.5mm}"
                 % tex(aw["title"][lang]))
    return "\n".join(o)


AW_TITLE = {"en": "Achievements and Awards", "it": "Riconoscimenti"}

# ---------------------------------------------------------------- Formazione ed Esperienza

EDU_TITLE = {"en": "Education", "it": "Formazione"}
EXP_TITLE = {"en": "Experience", "it": "Esperienza"}
THESIS_LAB = {"en": "Thesis", "it": "Tesi"}
SUP_LAB = {"en": "Supervisor", "it": "Relatore"}


def _fields(blk, n=4):
    """I primi n gruppi di graffe di un \\cventry, contando le annidate.

    Con una regex tipo \\{([^{}]*)\\} il primo campo, {\\textbf{Politecnico di Milano}},
    non viene riconosciuto affatto: gli indici slittano e si finisce per leggere il
    campo sbagliato. Qui si conta l'annidamento."""
    out, i = [], 0
    while len(out) < n and i < len(blk):
        if blk[i] == "{":
            depth, j = 1, i + 1
            while j < len(blk) and depth:
                depth += (blk[j] == "{") - (blk[j] == "}")
                j += 1
            out.append(blk[i + 1:j - 1].strip())
            i = j
        else:
            i += 1
    return out


def _theses():
    """Titolo, relatore e link delle due tesi proprie, da thesis.tex."""
    src = open(os.path.join(SRC, "resume", "thesis.tex"), encoding="utf-8").read()
    out = {}
    for blk in src.split(r"\cventry")[1:]:
        f = _fields(blk, 2)
        kind = "phd" if "PhD" in f[0] else "msc"
        sup = re.search(r"Supervisor:\s*([^}]*)\}", blk)
        url = re.search(r"\\url\{([^}]*)\}", blk)
        out[kind] = (f[1], sup.group(1).strip() if sup else "", url.group(1) if url else "")
    return out


def _entry(title, inst, date, extra=""):
    o = [r"{\fontsize{%s}{1.2em}\bodyfont\bfseries\color{darktext}%s}\par\vspace{0.5mm}"
         % (FS_TITLE, title),
         r"{\fontsize{%s}{1.2em}\bodyfont\color{graytext}"
         r"\addfontfeature{LetterSpace=8}\MakeUppercase{%s}}\par\vspace{0.4mm}" % (FS_INST, inst),
         r"{\fontsize{%s}{1.2em}\bodyfont\slshape\color{graytext}%s}\par" % (FS_SMALL, date)]
    if extra:
        o.append(r"\vspace{0.7mm}" + extra)
    o.append(r"\vspace{2.6mm}")
    return "\n".join(o)


AIRLAB_INST = "AIRLab, DEIB, Politecnico di Milano"

DEG_IT = {"phd": "Dottorato in Information Technology (con lode)",
          "msc": "Laurea magistrale in Ingegneria Informatica",
          "bsc": "Laurea triennale in Ingegneria dell'Informazione"}
DEG_EN = {"phd": "PhD in Information Technology (cum laude)",
          "msc": "MSc in Computer Science and Engineering",
          "bsc": "BSc in Information Engineering"}


def education_col(lang):
    """Titoli di studio, dal dottorato alla triennale.

    Date e tesi vengono da data.py: anni soltanto, come sul sito. Il relatore resta
    l'unico dato che sta solo nel .tex del CV."""
    th = _theses()
    edu = {"phd": None, "msc": None, "bsc": None}
    for e in D.EDUCATION:
        k = e["degree"]["en"][:3].lower()
        if k in edu and edu[k] is None:
            edu[k] = e
    o = []
    for key in ("phd", "msc", "bsc"):
        e = edu[key]
        extra = ""
        if e.get("thesis"):
            body = tex(e["thesis"])
            if e.get("thesis_url"):
                body = r"\href{%s}{%s}" % (e["thesis_url"], body)
            extra = (r"{\fontsize{%s}{1.3em}\bodyfont\color{darktext}" % FS_SMALL +
                     r"\textbf{%s:} %s}\par\vspace{0.3mm}" % (THESIS_LAB[lang], body))
            sup = th.get(key, ("", "", ""))[1]
            if sup:
                extra += ("\n" + r"{\fontsize{" + FS_SMALL +
                          r"}{1.2em}\bodyfont\color{graytext}"
                          r"%s: %s}\par" % (SUP_LAB[lang], tex(sup)))
        deg = (DEG_EN if lang == "en" else DEG_IT)[key]
        # l'affiliazione viene da data.py: sul sito e sul CV deve essere la stessa
        o.append(_entry(tex(deg), tex(e["inst"]), tex(D.period_of(e["period"], lang)), extra))
    return "\n".join(o)


def experience_col(lang):
    """Incarichi, dal piu recente. Le due voci AIRLab vengono da data.py, la terza
    dal CV perche solo li c'e la data al mese."""
    air = [e for e in D.EDUCATION if "AIRLab" in e["degree"]["en"]]
    post = next(e for e in D.EDUCATION if e["degree"]["en"] == "Postdoctoral Fellow")
    out = [_entry(tex(post["degree"][lang]), tex(post["inst"]),
                  tex(D.period_of(post["period"], lang)))]
    for e in reversed(air):                      # Social Media Manager, poi Member
        # i canali vengono da data.py, come sul sito: una fonte sola
        extra = ""
        if e.get("channels"):
            extra = (r"{\fontsize{" + FS_SMALL + r"}{1.25em}\bodyfont\color{darktext}" +
                     r"\hspace{0.9em}".join(
                         r"\href{%s}{\textcolor{awesome}{%s}\hspace{0.32em}%s}"
                         % (u, {"linkedin": r"\faLinkedin",
                                "instagram": r"\faInstagram"}[ic], tex(h))
                         for ic, h, u in e["channels"]) + r"}\par")
        out.append(_entry(tex(e["degree"][lang]), tex(e["inst"]),
                          tex(D.period_of(e["period"], lang)), extra))
    return "\n".join(out)


OVER_TITLE = {"en": "Overview", "it": "Sintesi"}
ABOUT_TITLE = {"en": "About", "it": "Chi sono"}


# Prima pagina: spazio sotto i quattro titoli, uguale per tutti, e larghezza delle due
# colonne. Quello che resta fra P1_LEFT e P1_RIGHT e lo spazio bianco in mezzo. Sotto
# 0.355 la riga "Corsi universitari o aziendali / Ore di didattica" non sta piu intera.
P1_GAP = "3.8mm"
P1_LEFT, P1_RIGHT = 0.585, 0.355


def _plain_title(t):
    """Titolo di sezione della prima pagina, in rame come nel resto del CV.

    Lo \\strut serve: una minipage [t] si aggancia all'altezza della prima riga, e
    quell'altezza dipende dalle lettere. "Education" ha d e t che salgono, "Experience"
    no, quindi i due filetti cadevano sfalsati di 3 punti. Lo strut impone a entrambe
    la stessa altezza di riga, indipendente da cosa c'e scritto.
    """
    return (r"{\fontsize{16pt}{1em}\bodyfont\bfseries\color{awesome}\strut %s}"
            r"\par\vspace{1.1mm}{\color{gray}\hrule height 0.9pt}\vspace{%s}\par"
            % (tex(t), P1_GAP))

# --- tre trattamenti ---------------------------------------------------------

def _awards_block(lang, gap="3.4mm"):
    return "\n".join([
        r"\vspace{%s}" % gap,
        r"{\fontsize{9pt}{1.15em}\bodyfont\color{darktext}%s}\par\vspace{1.4mm}"
        % tex(AW_TITLE[lang]),
        awards_list(lang)])


def col_v3(lang):
    """V3: cifra e etichetta sulla stessa riga di base, dettaglio sotto, filetto
    sottile fra una voce e l'altra. La riga di separazione fa il lavoro che nelle
    altre due fa lo spazio bianco, e permette di stringere."""
    o = [r"\begingroup\setlength{\parskip}{0pt}\setlength{\parindent}{0pt}"]
    for n, (v, lab, det) in enumerate(rows(lang)):
        if n:
            o.append(r"{\color{lighttext}\hrule height 0.4pt}\vspace{2.2mm}")
        head = r"{\fontsize{" + FS_TITLE + r"}{1em}\bodyfont\bfseries\color{darktext}%s}" % lab
        if v:
            head += (r"\hfill{\fontsize{%s}{1em}\headerfont\bfseries\color{awesome}%s}"
                     % (step(1), v))
        o.append(head + r"\par\vspace{0.6mm}")
        if det:
            o.append(r"{\fontsize{" + FS_SMALL + r"}{1.3em}\bodyfont\color{graytext}%s}\par" % det)
        o.append(r"\vspace{2.4mm}")
    o.append(r"{\color{lighttext}\hrule height 0.4pt}\vspace{2.2mm}")
    o.append(r"{\fontsize{" + FS_TITLE + r"}{1em}\bodyfont\bfseries\color{darktext}%s}\par\vspace{1.4mm}"
             % tex(AW_TITLE[lang]))
    o.append(awards_list(lang))
    o.append(r"\endgroup")
    return "\n".join(o)

def page1_block(lang):
    """Titolo, poi About | Sintesi, poi Formazione | Esperienza."""
    return "\n".join([
        r"\begingroup",
        r"\vspace{\acvSectionTopSkip}",
        r"\noindent\begin{minipage}[t]{%.3f\textwidth}" % P1_LEFT,
        _plain_title(ABOUT_TITLE[lang]),
        about_body(lang),
        r"\end{minipage}\hfill",
        r"\begin{minipage}[t]{%.3f\textwidth}" % P1_RIGHT,
        _plain_title(OVER_TITLE[lang]),
        col_v3(lang),
        r"\end{minipage}",
        r"\par\vspace{2.5mm}",
        r"\vspace{\acvSectionTopSkip}",
        r"\noindent\begin{minipage}[t]{%.3f\textwidth}" % P1_LEFT,
        _plain_title(EDU2_TITLE[lang]),
        education_col(lang),
        r"\end{minipage}\hfill",
        r"\begin{minipage}[t]{%.3f\textwidth}" % P1_RIGHT,
        _plain_title(EXP_TITLE[lang]),
        experience_col(lang),
        r"\end{minipage}",
        r"\endgroup",
        r"\par\vspace{2mm}",
    ])



# ---------------------------------------------------------------- ritocchi ai .tex

def patch_projects(txt, lang):
    """I ruoli dei progetti presi da data.py, cosi CV e sito dicono la stessa cosa.
    Nel .tex erano scritti a mano e due su cinque divergevano dal sito."""
    for pr in D.PROJECTS:
        role = tex(L(pr["role"], lang))
        lab = {"en": "Role", "it": "Ruolo"}[lang]
        txt = re.sub(r"(\\item \{)(?:Role|Ruolo): [^}]*(\}[^%]*?" + re.escape(pr["acro"]) + ")",
                     lambda m: m.group(1) + lab + ": " + role + m.group(2), txt)
    # sostituzione per posizione: le voci sono nell'ordine di data.py
    out, i = [], 0
    for chunk in re.split(r"(\\item \{(?:Role|Ruolo): [^}]*\})", txt):
        if re.match(r"\\item \{(?:Role|Ruolo): ", chunk) and i < len(D.PROJECTS):
            lab = {"en": "Role", "it": "Ruolo"}[lang]
            out.append(r"\item {%s: %s}" % (lab, tex(L(D.PROJECTS[i]["role"], lang))))
            i += 1
        else:
            out.append(chunk)
    return "".join(out)


AWARD_EXTRA = {
    "en": r"""
    \vspace{2mm}
    \cventry
        {Politecnico di Milano}
        {PhD Awarded \emph{Cum Laude}}
        {Milan, Italy}
        {May 2025}
        {
        \begin{cvitems}
            \item {Thesis: Adversarial and Generative Deep Learning for Data Privacy in Human-Centered Artificial Intelligence}
            \item {Link: \url{https://www.politesi.polimi.it/handle/10589/238117}}
        \end{cvitems}
        }
""",
    "it": r"""
    \vspace{2mm}
    \cventry
        {Politecnico di Milano}
        {Dottorato conseguito \emph{con lode}}
        {Milano, Italia}
        {maggio 2025}
        {
        \begin{cvitems}
            \item {Tesi: Adversarial and Generative Deep Learning for Data Privacy in Human-Centered Artificial Intelligence}
            \item {Link: \url{https://www.politesi.polimi.it/handle/10589/238117}}
        \end{cvitems}
        }
""",
}


def patch_awards(txt, lang):
    """La lode manca fra i riconoscimenti: c'e solo il premio Fibonacci."""
    return txt.replace(r"\end{cventries}", AWARD_EXTRA[lang] + r"\end{cventries}", 1)


# ---------------------------------------------------------------- pubblicazioni

PUBBLICAZIONI = ("journalpublications", "conferencepublications", "preprints")

# Spazio fra una pubblicazione e l'altra
PUB_FRA = "3.4mm"


def _voce_pub(blk):
    """Da un \\cventry gia tradotto ai dati della pubblicazione.

    Luogo, mese ed editore restano nei .tex ma non si stampano. Una riga che non si sa
    leggere ferma tutto: meglio di un dato che sparisce dal CV senza avvisare."""
    sede, titolo, _luogo, data, corpo = _fields(blk, 5)
    v = {"titolo": _lega(titolo),
         "sede": re.sub(r"\(([A-Za-z0-9]+) (\d{4})\)", r"(\1~\2)", sede),
         "anno": re.search(r"\d{4}", data).group(0), "autori": "", "stato": "", "link": []}
    for it in corpo.split(r"\item")[1:]:
        it = _fields(it, 1)[0]
        m = re.match(r"(Authors|Autori|Status|Stato|Publisher|Editore|DOI|Preprint|Proceedings):"
                     r"\s*(.*)", it, re.S)
        lab, val = m.groups() if m else ("Authors", it)          # alcune voci non hanno "Authors:"
        url = re.search(r"\\url\{([^}]*)\}", val)
        if url:
            v["link"].append(url.group(1))
        elif lab in ("Authors", "Autori") and not v["autori"]:
            val = re.sub(r"\s*\\\\\s*", " ", val)                # a capo forzati per la vecchia colonna
            v["autori"] = re.sub(r"(?<=\b[A-Z]\.) ", "~", val)   # le iniziali restano col cognome
        elif lab in ("Status", "Stato"):
            v["stato"] = val[0].upper() + val[1:]
        elif lab not in ("Publisher", "Editore"):
            raise ValueError("pubblicazione \"%s\": riga non riconosciuta: %s" % (titolo, it))
    return v


def pubblicazioni_tex(t, nome):
    """Riscrive un elenco di pubblicazioni, quattro righe a voce: titolo, autori, sede e, da
    solo, il DOI o lo stato. Nei preprint, che non hanno sede, lo stato e poi l'arXiv.

    L'anno sta a sinistra di un filo che unisce tutta la sezione, una volta per gruppo."""
    t = "\n".join(r for r in t.split("\n") if not r.lstrip().startswith("%"))
    voci = [_voce_pub(b) for b in t.split(r"\cventry")[1:]]
    o = [re.search(r"\\cvsection(\[[^\]]*\])?\{[^{}]*\}", t).group(0),
         r"\begingroup\setlength{\parskip}{0pt}\setlength{\parindent}{0pt}\hyphenpenalty=10000",
         r"\par\nopagebreak\vspace{%s}" % SEZ_SOPRA]
    for i, v in enumerate(voci):
        ultima = i == len(voci) - 1
        eti = "%s:%d" % (nome, i)
        anno = r"\rigaanno{%s}" % v["anno"]
        if i and voci[i - 1]["anno"] == v["anno"]:
            anno = r"\annocontinua{%s}{%s:%d}{%s}" % (eti, nome, i - 1, v["anno"])
        stato = [r"\mbox{\slshape %s}" % v["stato"]] if v["stato"] else []
        link = [_rimando(u) for u in v["link"]]
        righe = [[v["sede"]], stato + link] if v["sede"] else [stato, link]
        o += [r"\vocefilo{%s}{%%" % anno,
              r"  \rigatitolo{%s}" % v["titolo"],
              r"  \rigatesto{%s}" % v["autori"]]
        o += [r"  \rigagrigia{%s}" % r"\puntino{}".join(r) for r in righe if r]
        o[-1] += "}{%s}{%s}" % ("0pt" if ultima else PUB_FRA + "+0.6mm", eti)
        if not ultima:
            o.append(r"\vspace{%s}" % PUB_FRA)
    return "\n".join(o + [r"\vspace{%s}\endgroup" % SEZ_SOTTO, ""])


# ---------------------------------------------------------------- costruzione

# ---------------------------------------------------------------- surrogati di anteprima
# Il sandbox non ha sourcesanspro, fontawesome e academicons e non puo installarli
# (niente root, e il mirror TeX Live e a una release diversa). Questi file esistono solo
# nella cartella di compilazione, mai nel repo: servono a vedere l'impaginato, non a
# sostituire i pacchetti veri, che sulla macchina dell'utente ci sono.
ROBOTO = ("Path=fonts/,Extension=.ttf,UprightFont=*-%s,ItalicFont=*-%sItalic,"
          "BoldFont=*-%s,BoldItalicFont=*-%sItalic")

SHIMS = {
    "sourcesanspro.sty": r"""\ProvidesPackage{sourcesanspro}[surrogato di anteprima]
\DeclareOption*{}\ProcessOptions\relax
\RequirePackage{fontspec}
\newfontfamily\sourcesanspro[""" + ROBOTO % ("Regular", "", "Bold", "Bold") + r"""]{Roboto}
\newfontfamily\sourcesansprolight[""" + ROBOTO % ("Light", "Light", "Medium", "Medium") + r"""]{Roboto}
\setmainfont[""" + ROBOTO % ("Regular", "", "Bold", "Bold") + r"""]{Roboto}
""",
    "fontawesome.sty": r"""\ProvidesPackage{fontawesome}[surrogato di anteprima]
\RequirePackage{fontspec}
\newfontfamily\FAshim[Path=fonts/,Extension=.ttf]{FontAwesome}
\newcommand*{\faStar}{{\FAshim\symbol{"F005}}}
\newcommand*{\faGlobe}{{\FAshim\symbol{"F0AC}}}
\newcommand*{\faLinkedin}{{\FAshim\symbol{"F0E1}}}
\newcommand*{\faInstagram}{{\FAshim\symbol{"F16D}}}
\newcommand*{\faEnvelopeO}{{\FAshim\symbol{"F003}}}
\newcommand*{\faGithub}{{\FAshim\symbol{"F09B}}}
\newcommand*{\faGitlab}{{\FAshim\symbol{"F296}}}
\newcommand*{\faHome}{{\FAshim\symbol{"F015}}}
\newcommand*{\faPhone}{{\FAshim\symbol{"F095}}}
\newcommand*{\faReddit}{{\FAshim\symbol{"F1A1}}}
\newcommand*{\faSkype}{{\FAshim\symbol{"F17E}}}
\newcommand*{\faStackOverflow}{{\FAshim\symbol{"F16C}}}
\newcommand*{\faTwitter}{{\FAshim\symbol{"F099}}}
\newcommand*{\faXingSquare}{{\FAshim\symbol{"F169}}}
""",
    # i tre marchi accademici sono seguiti dalla loro etichetta testuale: senza glifo
    # la riga resta leggibile, e nell'anteprima si vede un punto al loro posto
    "academicons.sty": r"""\ProvidesPackage{academicons}[surrogato di anteprima]
\newcommand*{\aiGoogleScholar}{\textbullet}
\newcommand*{\aiScopus}{\textbullet}
\newcommand*{\aiOrcid}{\textbullet}
""",
}


def next_dir():
    os.makedirs(OUT, exist_ok=True)
    n = 1
    while os.path.exists(os.path.join(OUT, "b%02d" % n)):
        n += 1
    d = os.path.join(OUT, "b%02d" % n)
    return d


def build(lang, base, preview=True):
    d = os.path.join(base, lang)
    shutil.copytree(SRC, d)
    if preview:
        # Un surrogato si scrive solo se il pacchetto vero manca davvero. Scriverlo
        # sempre significherebbe coprire Source Sans Pro con Roboto anche su una
        # installazione TeX completa, e il CV uscirebbe con il carattere sbagliato
        # senza che nulla lo segnali.
        for name, body in SHIMS.items():
            if name == "academicons.sty":
                continue                      # non piu caricato: i glifi sono ai-*.pdf
            found = subprocess.run(["kpsewhich", name], capture_output=True, text=True)
            if found.stdout.strip():
                continue
            print("   %s non installato: uso il surrogato (Roboto al posto del font vero)"
                  % name)
            open(os.path.join(d, name), "w", encoding="utf-8").write(body)
    k = counts()
    NOTE = notes(k)

    # --- traduzione dei file che non rigenero io ---
    # Va fatta PRIMA di inserire le annotazioni: la tabella cerca \cvsection{Titolo} e
    # dopo l'inserimento il titolo non e piu adiacente alla graffa aperta.
    tr = (lambda s: s) if lang == "en" else apply_tr
    if lang != "en":
        for fp in [os.path.join(d, "resume.tex")] + glob.glob(os.path.join(d, "resume", "*.tex")):
            body = open(fp, encoding="utf-8").read()
            open(fp, "w", encoding="utf-8").write(apply_tr(body))

    # --- resume.tex: palette, preambolo, titolo dei file ---
    p = os.path.join(d, "resume.tex")
    t = open(p, encoding="utf-8").read()
    for name, key in (("awesome", "accent"), ("darktext", "dark"), ("text", "dark"),
                      ("graytext", "gray"), ("lighttext", "light"), ("pagebg", "page"),
                      ("myblue", "accent")):
        t = re.sub(r"\\definecolor\{%s\}\{HTML\}\{[0-9A-Fa-f]{6}\}" % name,
                   lambda m, v=PAL[key], n=name: r"\definecolor{%s}{HTML}{%s}" % (n, v), t)
    # il pacchetto academicons non serve piu: i due glifi sono file locali
    # il blocco di autorizzazione al trattamento dati non passa da nessuno stile della
    # classe: restava al corpo predefinito, 10.95pt, unico nel documento
    t = re.sub(r"\n(Autorizzo [^\n]+)",
               lambda m: "\n{\\fontsize{9pt}{1.35em}\\bodyfont\\color{graytext}" + m.group(1) + "\\par}",
               t)
    t = t.replace(r"\usepackage{academicons}", "% academicons: sostituito da ai-*.pdf")
    meta = {"en": dict(pdftitle="Eugenio Lomurno - Curriculum Vitae",
                       pdfsubject="Curriculum vitae of Eugenio Lomurno, "
                                  "postdoctoral fellow at AIRLab, Politecnico di Milano",
                       pdflang="en"),
            "it": dict(pdftitle="Eugenio Lomurno - Curriculum Vitae",
                       pdfsubject="Curriculum vitae di Eugenio Lomurno, "
                                  "assegnista di ricerca all'AIRLab, Politecnico di Milano",
                       pdflang="it")}[lang]
    # sostituzione letterale, non formattazione: PREAMBLE e pieno di % che in LaTeX
    # aprono un commento e in Python sarebbero segnaposto
    pre = PREAMBLE
    for k, v in meta.items():
        pre = pre.replace(k.upper(), v)
    t = t.replace(r"\begin{document}", pre + "\n" + r"\begin{document}", 1)
    # via la foto e via l'intestazione della classe, sostituita dalla nostra
    t = t.replace(r"\ifcvphoto\photo[circle,edge,left]{profile.jpg}\fi", "")
    t = t.replace(r"{\hypersetup{urlcolor=darktext}\makecvheader[C]}\hypersetup{urlcolor=myblue}",
                  header(lang) + "\n" + page1_block(lang))
    # --- ordine delle sezioni, uguale a quello del sito ---
    # Riscrivo l'elenco degli \input invece di riordinare le righe esistenti: cosi
    # l'ordine e dichiarato in un posto solo, SECTIONS, e vale per entrambe le lingue.
    # Prima pagina: solo titolo, About e Overview, distribuiti sull'altezza.
    # I due \vfill si dividono lo spazio libero, quindi About cade a circa un terzo e
    # l'Overview si appoggia al fondo; il \newpage e cio che rende misurabile lo spazio.
    # Spazi fissi fra i tre blocchi e tutto il residuo in fondo: i \vfill di prima
    # dividevano lo spazio in parti uguali e spingevano About e Sintesi a meta e in
    # fondo alla pagina. Ora stanno in alto e il vuoto resta sotto.
    inputs = "\n".join(r"\input{resume/%s}" % f for f, _ in SECTIONS)
    t = t.replace("% \\input{resume/about}\n", "")     # riga commentata, ora superflua
    i = t.index(r"\input{resume/education}")
    j = t.rindex(r"\input{resume/")
    j = t.index("\n", j)
    # tengo le righe commentate fuori: vengono sostituite in blocco
    t = t[:t.rindex("\n", 0, i) + 1] + inputs + t[j:]
    open(p, "w", encoding="utf-8").write(t)

    # --- sezioni rigenerate da data.py ---
    for name, body in (("tutoring", tutoring_tex(lang)), ("supervision", supervision_tex(lang))):
        open(os.path.join(d, "resume", name + ".tex"), "w", encoding="utf-8").write(body)


    # --- titolo del sito e annotazione a destra, sezione per sezione ---
    # La chiave e il nome del file, non il testo del titolo: dopo la traduzione il testo
    # cambia e cercarlo significava tenere due tabelle allineate a mano.
    for fname, patch in (("projects", patch_projects), ("awards_and_prizes", patch_awards)):
        fp = os.path.join(d, "resume", fname + ".tex")
        body = open(fp, encoding="utf-8").read()
        open(fp, "w", encoding="utf-8").write(patch(body, lang))

    if lang == "it":
        fp = os.path.join(d, "resume", "projects.tex")
        body = open(fp, encoding="utf-8").read()
        open(fp, "w", encoding="utf-8").write(body.replace(
            "Joint Research Platform (JRP) between Politecnico di Milano and EssilorLuxottica",
            "Joint Research Platform (JRP) tra Politecnico di Milano e EssilorLuxottica"))

    # --- il proprio nome in grassetto fra gli autori, come sul sito ---
    # Qui e non nei .tex: una pubblicazione nuova lo prende da sola.
    for fname in PUBBLICAZIONI:
        fp = os.path.join(d, "resume", fname + ".tex")
        body = open(fp, encoding="utf-8").read()
        open(fp, "w", encoding="utf-8").write(
            body.replace("E. Lomurno", r"\textbf{E. Lomurno}"))

    for fname, title in SECTIONS:
        fp = os.path.join(d, "resume", fname + ".tex")
        if not os.path.exists(fp):
            continue
        s = open(fp, encoding="utf-8").read()
        # [^{}]* e non [^}]*: con il secondo, un titolo che contiene una graffa annidata
        # come \cvsection{Overview \textcolor{darktext}{(agosto 2026)}} veniva troncato
        # alla prima chiusura e restava una graffa orfana. Cosi, semmai, non sostituisce.
        if title:
            s = re.sub(r"\\cvsection\{[^{}]*\}", r"\\cvsection{%s}" % tex(L(title, lang)),
                       s, count=1)
        n = NOTE.get(fname, {}).get(lang, "")
        if n:
            s = re.sub(r"\\cvsection\{([^{}]*)\}",
                       lambda m: r"\cvsection[%s]{%s}" % (n, m.group(1)), s, count=1)
        if fname in PUBBLICAZIONI:
            s = pubblicazioni_tex(s, fname)
        elif r"\cventry" in s:                          # didattica e supervisioni sono gia pronte
            s = voci_tex(s, fname, lang)
        open(fp, "w", encoding="utf-8").write(s)

    return d


def compile_pdf(d):
    for _ in range(2):
        r = subprocess.run(["xelatex", "-interaction=nonstopmode", "resume.tex"],
                           cwd=d, capture_output=True, text=True)
    pdf = os.path.join(d, "resume.pdf")
    if not os.path.exists(pdf):
        return None, r
    # xelatex esce con codice 0 anche quando una macro non e stata definita: gli
    # errori stanno nel log, non nel codice d'uscita.
    log = open(os.path.join(d, "resume.log"), encoding="utf-8", errors="replace").read()
    for e in dict.fromkeys(l for l in log.splitlines() if l.startswith("! ")):
        print("   ERRORE:", e)
    return pdf, r


DEST = ROOT
NAMES = {"en": "CV_Eugenio_Lomurno_EN.pdf", "it": "CV_Eugenio_Lomurno_IT.pdf"}


def publish_to(pdf, name):
    """Copia il PDF nella radice, togliendo prima il vecchio.

    Sovrascrivere direttamente fallisce con PermissionError quando la cartella e
    sincronizzata (OneDrive, Dropbox) e il file e aperto o bloccato dal client di
    sincronizzazione: il vecchio PDF resta al suo posto e sembra che sia tutto a
    posto. Cancellare prima aggira il blocco; se non basta, meglio dirlo forte.
    """
    dst = os.path.join(DEST, name)
    try:
        if os.path.exists(dst):
            try:
                os.remove(dst)
            except PermissionError:
                pass      # cartella che vieta le cancellazioni: si sovrascrive sul posto
        shutil.copy(pdf, dst)
        return True
    except (PermissionError, OSError) as e:
        print("   NON pubblicato: %s (%s)" % (name, e.__class__.__name__))
        print("   Il file e bloccato: chiudilo, oppure metti in pausa la sincronizzazione.")
        return False

if __name__ == "__main__":
    import sys
    base = next_dir()
    os.makedirs(base)
    publish = "--publish" in sys.argv
    for lang in ("en", "it"):
        d = build(lang, base)
        pdf, r = compile_pdf(d)
        print(lang, "->", pdf or "FALLITO")
        if not pdf:
            print("\n".join(r.stdout.splitlines()[-40:]))
        elif publish:
            ok = publish_to(pdf, NAMES[lang])
            if lang == "en":
                ok &= publish_to(pdf, "CV_Eugenio_Lomurno.pdf")
            if ok:
                print("   pubblicato in", NAMES[lang])
            else:
                sys.exit(1)
