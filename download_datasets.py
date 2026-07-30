"""
Скрипт для загрузки датасетов D&D
Запусти один раз: python download_datasets.py
"""

import json
import os
from pathlib import Path
from datasets import load_dataset
import pandas as pd

# Создаём папку для данных
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

def download_alpaca_dataset():
    """
    Загружает D&D 5e Alpaca Dataset
    Источник: https://huggingface.co/datasets/jason-oneal/dnd-5e-dataset
    """
    print("📥 Загрузка D&D 5e Alpaca Dataset...")
    
    try:
        # Загружаем датасет
        dataset = load_dataset("jason-oneal/dnd-5e-dataset")
        
        # Преобразуем в список словарей
        data = []
        for item in dataset["train"]:
            entry = {
                "instruction": item.get("instruction", ""),
                "input": item.get("input", ""),
                "output": item.get("output", "")
            }
            data.append(entry)
        
        # Сохраняем в JSON
        output_file = DATA_DIR / "dnd_alpaca.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ Сохранено {len(data)} записей в {output_file}")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка загрузки Alpaca датасета: {e}")
        return False

def download_srd_dataset():
    """
    Загружает D&D 5.2.1 SRD RAG Evaluation Dataset
    Источник: https://huggingface.co/datasets/datapizza-ai-lab/dnd5e-srd-qa
    """
    print("📥 Загрузка D&D SRD RAG датасета...")
    
    try:
        # Загружаем датасет
        dataset = load_dataset("datapizza-ai-lab/dnd5e-srd-qa")
        
        # Объединяем все сплиты
        all_data = []
        for split in dataset.keys():
            for item in dataset[split]:
                entry = {
                    "question": item.get("question", ""),
                    "answer": item.get("answer", ""),
                    "passages": item.get("passages", []),
                    "difficulty": item.get("difficulty", "unknown")
                }
                all_data.append(entry)
        
        # Сохраняем в JSON
        output_file = DATA_DIR / "dnd_srd_qa.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ Сохранено {len(all_data)} записей в {output_file}")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка загрузки SRD датасета: {e}")
        return False

def create_combined_dataset():
    """
    Создаёт объединённый датасет для RAG
    """
    print("🔄 Создание объединённого датасета...")
    
    combined = []
    
    # Загружаем Alpaca
    alpaca_file = DATA_DIR / "dnd_alpaca.json"
    if alpaca_file.exists():
        with open(alpaca_file, 'r', encoding='utf-8') as f:
            alpaca_data = json.load(f)
            for item in alpaca_data:
                combined.append({
                    "text": f"{item['instruction']} {item['input']} {item['output']}",
                    "type": "alpaca",
                    "instruction": item['instruction'],
                    "input": item['input'],
                    "output": item['output']
                })
    
    # Загружаем SRD
    srd_file = DATA_DIR / "dnd_srd_qa.json"
    if srd_file.exists():
        with open(srd_file, 'r', encoding='utf-8') as f:
            srd_data = json.load(f)
            for item in srd_data:
                combined.append({
                    "text": f"{item['question']} {' '.join(item['passages'])} {item['answer']}",
                    "type": "srd",
                    "question": item['question'],
                    "answer": item['answer'],
                    "passages": item['passages'],
                    "difficulty": item.get('difficulty', 'unknown')
                })
    
    # Сохраняем объединённый
    output_file = DATA_DIR / "dnd_combined.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Создан объединённый датасет: {len(combined)} записей")
    return True

def main():
    print("="*60)
    print("🧙‍♂️ ЗАГРУЗКА ДАТАСЕТОВ D&D ДЛЯ АРХИМАГА")
    print("="*60)
    
    # Скачиваем датасеты
    success_alpaca = download_alpaca_dataset()
    success_srd = download_srd_dataset()
    
    if success_alpaca or success_srd:
        create_combined_dataset()
        print("\n✅ Все датасеты загружены!")
        print(f"📁 Данные сохранены в папке: {DATA_DIR}")
        print("\nТеперь можно запускать бота: python main.py")
    else:
        print("\n❌ Не удалось загрузить датасеты.")
        print("Проверьте интернет-соединение и установку библиотек:")
        print("  pip install datasets pandas")

if __name__ == "__main__":
    main()