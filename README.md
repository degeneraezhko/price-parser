# Price Parser

Парсер цен с маркетплейсов с экспортом в CSV/JSON и уведомлениями о снижении цены.

## Что делает

- Парсинг цен с заданных URL (поддержка кастомных селекторов)
- История цен для каждого товара
- Экспорт в CSV и JSON
- Уведомление при снижении цены ниже заданного порога
- Запуск по расписанию (cron)
- Логирование всех операций

## Как сделано

- **Python 3.10+**, requests + BeautifulSoup4
- Конфигурация через YAML-файл
- SQLite для истории цен
- CLI-интерфейс (argparse)
- Scheduled режим через APScheduler (опционально)

## Стек

`Python` `requests` `BeautifulSoup4` `SQLite` `PyYAML` `argparse`

## Запуск

```bash
pip install -r requirements.txt

# Разовый парсинг
python parser.py --config products.yaml

# С экспортом в CSV
python parser.py --config products.yaml --export csv

# По расписанию (каждые 6 часов)
python parser.py --config products.yaml --schedule --interval 6
```

## Конфигурация (products.yaml)

```yaml
products:
  - name: "Ноутбук X"
    url: "https://example.com/product/123"
    selector: ".price-current"
    target_price: 50000

settings:
  db_path: "prices.db"
  export_dir: "exports/"
  notify_on_drop: true
```

## Скриншоты

См. `/screenshots/`
