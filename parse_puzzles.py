import csv
import io
import json
import zstandard as zstd

INPUT_FILE = "lichess_db_puzzle.csv.zst"
OUTPUT_FILE = "puzzles.json"

# Собираем по 500 проверенных задач для каждого диапазона рейтинга (шаг 100)
# От 400 до 2400 -> итого 10 000 идеальных задач (~1 МБ)
PER_BUCKET = 500
buckets = {r: [] for r in range(400, 2500, 100)}

print("Читаем архив Lichess и отбираем лучшие задачи...")

with open(INPUT_FILE, "rb") as fh:
    dctx = zstd.ZstdDecompressor()
    with dctx.stream_reader(fh) as reader:
        text_stream = io.TextIOWrapper(reader, encoding="utf-8")
        csv_reader = csv.DictReader(text_stream)

        for row in csv_reader:
            # Проверяем, заполнены ли все корзины
            if all(len(b) >= PER_BUCKET for b in buckets.values()):
                break

            rating = int(row["Rating"])
            popularity = int(row["Popularity"])
            nb_plays = int(row["NbPlays"])

            # Берем только популярные задачи, которые решали много людей
            if popularity < 85 or nb_plays < 500:
                continue

            # Округляем рейтинг вниз до сотни (например, 1245 -> 1200)
            bucket_key = (rating // 100) * 100

            if bucket_key in buckets and len(buckets[bucket_key]) < PER_BUCKET:
                buckets[bucket_key].append({
                    "id": row["PuzzleId"],
                    "fen": row["FEN"],
                    "moves": row["Moves"].split(" "),
                    "rating": rating
                })

total = sum(len(b) for b in buckets.values())
print(f"Готово! Собрано {total} проверенных задач.")

with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
    json.dump(buckets, out, separators=(",", ":"))

print(f"Файл {OUTPUT_FILE} успешно создан!")