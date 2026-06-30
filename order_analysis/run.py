#!/usr/bin/env python3
"""Точка входа для пакетного анализа заказов"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path("/content/order_analysis")))

from src.analyzer import OrderAnalyzer
import config


def main():
    """Главная функция."""
    print("=" * 60)
    print("ПАКЕТНЫЙ АНАЛИЗ ЗАКАЗОВ")
    print("=" * 60)
    print()

    # Проверка наличия файлов
    data_files = list(config.DATA_DIR.glob("*.csv"))
    if not data_files:
        print("❌ ОШИБКА: В папке data/ нет CSV файлов!")
        print(f"   Путь: {config.DATA_DIR}")
        return

    analyzer = OrderAnalyzer(
        data_dir=config.DATA_DIR,
        reports_dir=config.REPORTS_DIR,
        logs_dir=config.LOGS_DIR,
        output_filename=config.OUTPUT_FILENAME,
        log_filename=config.LOG_FILENAME,
        status_column=config.STATUS_COLUMN,
        target_status=config.TARGET_STATUS,
        amount_column=config.AMOUNT_COLUMN
    )

    results_df = analyzer.process_all_files()
    stats = analyzer.get_stats()

    print("\n" + "=" * 60)
    print("ИТОГОВАЯ СТАТИСТИКА")
    print("=" * 60)
    print(f"✓ Успешно обработано: {stats['processed']}")
    print(f"✗ Файлов с ошибками: {stats['errors']}")

    if stats["errors"] > 0:
        print(f"\n⚠️ Детали ошибок сохранены в: {analyzer.log_path}")
        print("   Проверьте файл errors.log в папке logs/")
    else:
        print("\n✅ Все файлы обработаны успешно!")


if __name__ == "__main__":
    main()
