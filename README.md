# Airfoil Processor (Airfoil Normalizer & Re-sampler)

[Russian version below / Русская версия ниже](#russian-version)

A professional engineering utility for processing, normalizing, and re-sampling aerodynamic airfoil coordinates. 

## Features
*   **Batch Processing:** Process multiple `.dat` files from a directory at once.
*   **Normalization:** Scales airfoil to unit chord length (1.0) and moves leading edge to (0,0).
*   **Alignment:** Automatically aligns the chord line with the X-axis.
*   **Smart Re-sampling:** Generates 1000+ points with progressive density (higher density at leading and trailing edges) for better CFD/CAD compatibility.
*   **Visualization:** Built-in tool to preview processed airfoils using Matplotlib.
*   **Multilingual Support:** Interface available in English and Russian.

## Installation
1. Clone the repository.
2. Install dependencies:
   ```bash
   pip install numpy scipy matplotlib
   ```
3. Run the application:
   ```bash
   python NP.py
   ```

---

<a name="russian-version"></a>
# Airfoil Processor (Обработка профилей крыла)

Специализированная инженерная утилита для обработки, нормализации и пересэмплирования координат аэродинамических профилей.

## Основные возможности
*   **Пакетная обработка:** Обработка всех `.dat` файлов в папке за один раз.
*   **Нормализация:** Масштабирование профиля до длины хорды 1.0 и перенос передней кромки в (0,0).
*   **Выравнивание:** Автоматическое совмещение линии хорды с осью X.
*   **Умное пересэмплирование:** Генерация 1000+ точек с прогрессивной плотностью (высокая плотность у передней и задней кромок) для лучшей совместимости с CFD и CAD.
*   **Визуализация:** Встроенный инструмент предварительного просмотра профилей с помощью Matplotlib.
*   **Мультиязычность:** Интерфейс доступен на английском и русском языках.

## Установка
1. Клонируйте репозиторий.
2. Установите зависимости:
   ```bash
   pip install numpy scipy matplotlib
   ```
3. Запустите программу:
   ```bash
   python NP.py
   ```

