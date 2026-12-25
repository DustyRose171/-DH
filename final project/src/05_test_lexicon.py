import sys
from pathlib import Path
import json

sys.path.insert(0, str(Path(__file__).parent))
from female_lexicon import find_female_matches, best_person

sys.stdout.reconfigure(encoding="utf-8")
records = [json.loads(line) for line in Path("data/raw/bld_cards.jsonl").read_text(encoding="utf-8").splitlines()]

# quick manual test strings
samples = [
    "От Бориса к Настасье",
    "От Оксиньи и Онаньи к Родивону и Татьяне",
    "От Семьюновой жены к Игучку",
    "От Трухи и бродских крестьян госпоже Анне и господам Ондрею и Олександру",
    "К ткачихе о присылке вытканной холстинки",
    "Фрагмент письма к женщине с упоминанием Юрия",
    "Указания жене о покупках и об отдаче ребенка в обучение грамоте",
    "От Домажира к мужу его сестры Якову",
    "От Гаврилы Постни к его зятю Григорию и сестре Улите",
    "От Онцифора к бабушке Маремьяне",
    "Фрагмент с упоминанием матери и Якима",
    "Завещание Ульяны",
    "Записи Марты: начало письма от Марты",
    "Письмо девушки о выдаче ее замуж",
    "Письмо к брату — просьба вдовы о помощи по хозяйству",
    "От Янки с ее мужем Селятой к свахе Ярине",
    "От Ивана и Мирославы к Ивану и неизвестному адресату (просьба передать падчерице требование прислать холст)",
    "Фрагмент письма от матери к сыну",
    "От Говеновой вдовы к Неженцу",
    "Официальная запись о поручительстве вдовы Оленца Гюргию",
]
for s in samples:
    ms = find_female_matches(s)
    print("\n", s)
    for m in ms:
        print("   ", m.text, "->", m.canonical, m.kind, "amb" if m.ambiguous else "")
    print("   best:", best_person(ms).canonical if best_person(ms) else None)
