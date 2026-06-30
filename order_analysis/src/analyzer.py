"""Модуль для пакетного анализа данных о заказах"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Union
import pandas as pd


class OrderAnalyzer:
    """Класс для пакетной обработки CSV-файлов с заказами."""

    def __init__(self, data_dir: Union[str, Path],
                 reports_dir: Union[str, Path],
                 logs_dir: Union[str, Path],
                 output_filename: str = "summary_report.csv",
                 log_filename: str = "errors.log",
                 status_column: str = "status",
                 target_status: str = "Delivered",
                 amount_column: str = "total_amount"):

        self.data_dir = Path(data_dir)
        self.reports_dir = Path(reports_dir)
        self.logs_dir = Path(logs_dir)
        self.output_path = self.reports_dir / output_filename
        self.log_path = self.logs_dir / log_filename

        self.status_column = status_column
        self.target_status = target_status
        self.amount_column = amount_column

        self.processed_files = 0
        self.error_files = 0

        self._setup_logging()

    def _setup_logging(self):
        """Настройка логирования ошибок"""
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            level=logging.ERROR,
            format="%(asctime)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(self.log_path, encoding="utf-8"),
                logging.StreamHandler()
            ],
            force=True
        )
        self.logger = logging.getLogger(__name__)

    def load_file(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Чтение CSV-файла с обработкой ошибок."""
        try:
            if not file_path.exists():
                raise FileNotFoundError(f"Файл не найден: {file_path}")

            # Пробуем разные кодировки
            df = None
            for encoding in ['utf-8', 'cp1251', 'latin1']:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue

            if df is None:
                raise UnicodeDecodeError("Не удалось определить кодировку файла")

            if df.empty:
                raise ValueError("Файл пустой")

            # Проверка обязательных колонок
            required_cols = [self.status_column, self.amount_column]
            missing = [col for col in required_cols if col not in df.columns]
            if missing:
                raise KeyError(f"Отсутствуют колонки: {missing}")

            return df

        except Exception as e:
            error_msg = f"Ошибка чтения файла {file_path.name}: {str(e)}"
            self.logger.error(error_msg)
            print(f"✗ {file_path.name:20} | ОШИБКА ЧТЕНИЯ: {str(e)}")
            return None

    def filter_delivered(self, df: pd.DataFrame) -> pd.DataFrame:
        """Фильтрация заказов со статусом 'Delivered'."""
        return df[df[self.status_column] == self.target_status].copy()

    def calculate_metrics(self, df: pd.DataFrame, filename: str) -> Dict:
        """
        Расчет метрик с проверкой валидности данных.
        Если нет валидных числовых значений - вызывает исключение.
        """
        # Очистка данных
        amounts = pd.to_numeric(df[self.amount_column], errors='coerce')
        valid_amounts = amounts.dropna()

        # КРИТИЧЕСКАЯ ПРОВЕРКА: если нет валидных значений - это ошибка файла
        if len(valid_amounts) == 0:
            raise ValueError(f"В колонке {self.amount_column} отсутствуют числовые значения (все значения некорректны)")

        return {
            "total_revenue": round(valid_amounts.sum(), 2),
            "avg_check": round(valid_amounts.mean(), 2),
            "order_count": int(len(valid_amounts))
        }

    def process_file(self, file_path: Path) -> Optional[Dict]:
        """Обработка одного файла полностью. Возвращает None при любой ошибке."""
        try:
            # Загрузка
            df = self.load_file(file_path)
            if df is None:
                return None

            # Фильтрация только доставленных
            df_filtered = self.filter_delivered(df)

            # Проверка: если нет доставленных заказов - это не ошибка файла,
            # но метрики будут нулевые. Однако если total_amount некорректный - ошибка.
            if df_filtered.empty:
                # Проверим, есть ли вообще данные в файле с корректными числами
                test_amounts = pd.to_numeric(df[self.amount_column], errors='coerce')
                if test_amounts.isna().all():
                    raise ValueError("Все значения total_amount некорректные (не числа)")

            # Расчет метрик (с валидацией)
            metrics = self.calculate_metrics(df_filtered, file_path.name)
            metrics["filename"] = file_path.name

            return metrics

        except Exception as e:
            error_msg = f"Ошибка обработки файла {file_path.name}: {str(e)}"
            self.logger.error(error_msg)
            print(f"✗ {file_path.name:20} | ОШИБКА ОБРАБОТКИ: {str(e)}")
            return None

    def process_all_files(self) -> pd.DataFrame:
        """Обработка всех CSV-файлов в папке data/."""
        csv_files = list(self.data_dir.glob("*.csv"))

        if not csv_files:
            print("⚠️ CSV-файлы не найдены в папке data/")
            return pd.DataFrame()

        print(f"Найдено файлов: {len(csv_files)}\n")
        results = []

        for file_path in csv_files:
            result = self.process_file(file_path)

            if result is not None:
                results.append(result)
                self.processed_files += 1
                print(f"✓ {file_path.name:20} | Заказов: {result['order_count']:4} | "
                      f"Сумма: ${result['total_revenue']:>12.2f} | Средний: ${result['avg_check']:.2f}")
            else:
                self.error_files += 1

        # Сохранение результатов только успешных файлов
        if results:
            df_results = pd.DataFrame(results)
            df_results = df_results[["filename", "order_count", "total_revenue", "avg_check"]]

            self.reports_dir.mkdir(parents=True, exist_ok=True)
            df_results.to_csv(self.output_path, index=False, encoding="utf-8")
            print(f"\n✓ Отчет сохранен: {self.output_path}")

        return pd.DataFrame(results) if results else pd.DataFrame()

    def get_stats(self) -> Dict[str, int]:
        """Возвращает статистику обработки."""
        return {
            "processed": self.processed_files,
            "errors": self.error_files
        }
