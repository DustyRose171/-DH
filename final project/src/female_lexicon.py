"""Lexicon of female persons and female-referring terms for BLD summaries.

This is deliberately a *candidate generator*, not an automatic gender oracle.
Every match is checked against the card/text by a human.  Regexes target
specific inflected forms rather than bare stems: for example, "жена" is
matched, but "жених" and "женитьба" are not; "игуменья" is matched, but the
male "игумену" is not.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    canonical: str
    pattern: str
    kind: str = "name"  # name, kinship, occupation, status, other
    ambiguous: bool = False


# Proper names.  Endings cover nominative/genitive/dative/accusative/
# instrumental forms that occur in BLD summaries; not every Old Russian
# spelling is listed.  Ambiguous names (e.g. Gostjata) are flagged.
NAMES: list[Entry] = [
    Entry("Анна", r"анн(?:а|ы|е|у|ой|ою)"),
    Entry("Анастасия", r"анастас(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Настасья", r"(?:настас|ностас)(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Настасия", r"настас(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Настя", r"наст(?:я|е|и|ю|ей|ею)"),
    Entry("Мария", r"мари(?:я|и|е|ю|ей|ею)"),
    Entry("Марья", r"марь(?:я|и|е|ю|ей|ею)"),
    Entry("Марина", r"марин(?:а|ы|е|у|ой|ою)"),
    Entry("Марена", r"марен(?:а|ы|е|у|ой|ою)"),
    Entry("Маремьяна", r"маремьян(?:а|ы|е|у|ой|ою)"),
    Entry("Марфа", r"марф(?:а|ы|е|у|ой|ою)"),
    Entry("Марьяна", r"марьян(?:а|ы|е|у|ой|ою)"),
    Entry("Матрона", r"матрон(?:а|ы|е|у|ой|ою)"),
    Entry("Ульяна", r"ульян(?:а|ы|е|у|ой|ою)"),
    Entry("Иулиания", r"иулиан(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Юлия", r"юли(?:я|и|е|ю|ей|ею)"),
    Entry("Юлиания", r"юлиан(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Феврония", r"феврон(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Фоврония", r"фоврон(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Феодосия", r"феодос(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Федосья", r"федос(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Федосия", r"федос(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Фекла", r"фекл(?:а|ы|е|у|ой|ою)"),
    Entry("Варвара", r"варвар(?:а|ы|е|у|ой|ою)"),
    Entry("Екатерина", r"(?:е)?катерин(?:а|ы|е|у|ой|ою)"),
    Entry("Ирина", r"ирин(?:а|ы|е|у|ой|ою)"),
    Entry("Пелага", r"пелаг(?:а|и|е|у|ой|ою|ея|еи|ее|ею|еей|еею|ия|ии|ие|ию|ией|иею)"),
    Entry("Евдокия", r"евдок(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Овдокия", r"овдок(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Софья", r"соф(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("София", r"соф(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Маланья", r"малан(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Мелания", r"мелан(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Милуша", r"милуш(?:а|и|е|у|ей|ею)", ambiguous=True),
    Entry("Домна", r"домн(?:а|ы|е|у|ой|ою)"),
    Entry("Агафья", r"агаф(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Огафья", r"огаф(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Фетинья", r"фетин(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Фотиния", r"фотин(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Офимья", r"офим(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Ефимия", r"ефим(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Хрестина", r"хрестин(?:а|ы|е|у|ой|ою)"),
    Entry("Христина", r"христин(?:а|ы|е|у|ой|ою)"),
    Entry("Неждана", r"неждан(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Голуба", r"голуб(?:а|ы|е|у)", ambiguous=True),
    Entry("Любава", r"любав(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Прекраса", r"прекрас(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Забава", r"забав(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Гостята", r"гостят(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Нежка", r"нежк(?:а|и|е|у|ой|ою)", ambiguous=True),
    Entry("Перешка", r"перешк(?:а|и|е|у|ой|ою)", ambiguous=True),
    Entry("Рощена", r"рощен(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Лукерья", r"лукер(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Лукерия", r"лукер(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Оксинья", r"оксин(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Аксинья", r"аксин(?:ья|ьи|ье|ью|ьей|ьею)"),
    Entry("Ксения", r"ксени(?:я|и|е|ю|ей|ею)"),
    Entry("Татьяна", r"татьян(?:а|ы|е|у|ой|ою)"),
    Entry("Ярина", r"ярин(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Офросения", r"офросен(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Ефросиния", r"ефросен(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Ефросинья", r"ефрос(?:инья|иньи|инье|инью|иньей|иньею)"),
    Entry("Евфимия", r"евфим(?:ия|ии|ие|ию|ией|иею|ьи|ье|ью|ьей|ьею)"),
    Entry("Харитания", r"харитан(?:ия|ии|ие|ию|ией|иею)"),
    Entry("Янка", r"янк(?:а|и|е|у|ой|ою)", ambiguous=True),
    Entry("Мирослава", r"мирослав(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Марта", r"март(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Передьслава", r"передьслав(?:а|ы|е|у|ой|ою)"),
    Entry("Предслава", r"предслав(?:а|ы|е|у|ой|ою)"),
    Entry("Олена", r"олен(?:а|ы|е|у|ой|ою)"),
    Entry("Елена", r"елен(?:а|ы|е|у|ой|ою)"),
    Entry("Улита", r"улит(?:а|ы|е|у|ой|ою)"),
    Entry("Онанья", r"онан(?:ья|ьи|ье|ью|ьей|ьею)", ambiguous=True),
    Entry("Кволина", r"кволин(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Олисава", r"олисав(?:а|ы|е|у|ой|ою)"),
    Entry("Милослава", r"милослав(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Радослава", r"радослав(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Сбыслава", r"сбыслав(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Доброслава", r"доброслав(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Ярослава", r"ярослав(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Вышеслава", r"вышеслав(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Рогнеда", r"рогнед(?:а|ы|е|у|ой|ою)"),
    Entry("Доброгоста", r"доброгост(?:а|ы|е|у|ой|ою)", ambiguous=True),
    Entry("Миловида", r"миловид(?:а|ы|е|у|ой|ою)", ambiguous=True),
]

# Female-referring common nouns / kinship / occupation / status terms.
TERMS: list[Entry] = [
    Entry("мать", r"мат(?:ь|и|ер(?:ь|и|ью)|ушк[аиуеой]*)", "kinship"),
    Entry("жена", r"жен(?:а|ы|у|е|ой|ою)", "kinship"),
    Entry("женщина", r"женщин[аыуеой]*", "status"),
    Entry("вдова", r"вдов(?:а|ы|у|е|ой|ою)", "status"),
    Entry("девушка", r"девушк[аиуеой]*", "other"),
    Entry("девка", r"девк[аиуеой]*", "other"),
    Entry("девица", r"девиц[аыуеой]*", "other"),
    Entry("отроковица", r"отроковиц[аыуеой]*", "other"),
    Entry("невеста", r"невест(?:а|ы|у|е|ой|ою)", "kinship"),
    Entry("невестка", r"невестк[аиуеой]*", "kinship"),
    Entry("дочь", r"доч(?:ь|ери|ерью|ерь|к[аиуеой]*)", "kinship"),
    Entry("сестра", r"сестр(?:а|ы|у|е|ой|ою|иц[аыуеой]*)", "kinship"),
    Entry("тетка", r"тетк[аиуеой]*", "kinship"),
    Entry("тетушка", r"тетушк[аиуеой]*", "kinship"),
    Entry("сноха", r"снох[аиуеой]*", "kinship"),
    Entry("кормилица", r"кормилиц[аыуеой]*", "occupation"),
    Entry("госпожа", r"госпож[аиуеой]*", "status"),
    Entry("боярыня", r"боярын(?:я|и|е|ю|ей|ею)", "status"),
    Entry("княгиня", r"княгин(?:я|и|е|ю|ей|ею)", "status"),
    Entry("монахиня", r"монахин(?:я|и|е|ю|ей|ею)", "occupation"),
    Entry("черница", r"черниц[аыуеой]*", "occupation"),
    Entry("послушница", r"послушниц[аыуеой]*", "status"),
    Entry("игуменья", r"игумен(?:ья|ьи|ье|ью|ьей|ьею)", "occupation"),
    Entry("попадья", r"попад(?:ья|ьи|ье|ью|ьей|ьею)", "occupation"),
    Entry("ткачиха", r"ткачих[аиуеой]*", "occupation"),
    Entry("рабыня", r"рабын[яиюеой]*", "status"),
    Entry("сваха", r"свах[аиуеой]*", "occupation"),
    Entry("бабушка", r"бабушк[аиуеой]*", "kinship"),
    Entry("мачеха", r"мачех[аиуеой]*", "kinship"),
    Entry("падчерица", r"падчериц[аыуеой]*", "kinship"),
    Entry("внучка", r"внучк[аиуеой]*", "kinship"),
    Entry("племянница", r"племянниц[аыуеой]*", "kinship"),
    Entry("крестьянка", r"крестьянк[аиуеой]*", "status"),
]

COMPILED = [(e, re.compile(r"(?<!\w)" + e.pattern + r"(?!\w)", re.I)) for e in NAMES + TERMS]


@dataclass(frozen=True)
class Match:
    start: int
    end: int
    text: str
    canonical: str
    kind: str
    ambiguous: bool


def find_female_matches(text: str) -> list[Match]:
    """Return all female-name/term matches, preferring names over roles in overlaps."""
    matches: list[Match] = []
    for entry, rx in COMPILED:
        for m in rx.finditer(text or ""):
            matches.append(
                Match(
                    start=m.start(),
                    end=m.end(),
                    text=m.group(0),
                    canonical=entry.canonical,
                    kind=entry.kind,
                    ambiguous=entry.ambiguous,
                )
            )
    if not matches:
        return []
    matches.sort(key=lambda x: (x.start, 0 if x.kind == "name" else 1))
    kept: list[Match] = []
    for m in matches:
        if any(k.start == m.start and k.end == m.end and k.canonical == m.canonical for k in kept):
            continue
        kept.append(m)
    return kept


def best_person(matches: list[Match]) -> Match | None:
    """Choose one representative match for a person component."""
    if not matches:
        return None
    names = [m for m in matches if m.kind == "name"]
    if names:
        return sorted(names, key=lambda x: (x.ambiguous, x.start))[0]
    return sorted(matches, key=lambda x: (x.kind != "kinship", x.kind != "occupation", x.start))[0]
