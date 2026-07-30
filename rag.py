"""
RAG (Retrieval-Augmented Generation) система для Архимага
Использует TF-IDF для поиска релевантных фрагментов в датасетах D&D
"""

import json
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from pathlib import Path
import pickle
import re
from logger import setup_logger

logger = setup_logger(__name__)

class DnDRAG:
    def __init__(self, data_dir="data"):
        self.data_dir = Path(data_dir)
        self.corpus = []
        self.metadata = []
        self.vectorizer = None
        self.matrix = None
        self.is_ready = False
        
    def load_dataset(self, dataset_file="dnd_combined.json"):
        """Загружает объединённый датасет"""
        file_path = self.data_dir / dataset_file
        
        if not file_path.exists():
            logger.warning(f"Датасет не найден: {file_path}")
            # Пробуем загрузить отдельные датасеты
            self._load_individual_datasets()
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.corpus = []
            self.metadata = []
            for item in data:
                if item.get('text'):
                    self.corpus.append(item['text'])
                    self.metadata.append(item)
            
            logger.info(f"✅ Загружено {len(self.corpus)} записей из {dataset_file}")
            self._build_index()
            
        except Exception as e:
            logger.error(f"Ошибка загрузки датасета: {e}")
            self._load_individual_datasets()
    
    def _load_individual_datasets(self):
        """Загружает отдельные датасеты если объединённый не найден"""
        logger.info("Попытка загрузки отдельных датасетов...")
        
        # Загружаем Alpaca
        alpaca_file = self.data_dir / "dnd_alpaca.json"
        if alpaca_file.exists():
            with open(alpaca_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for item in data:
                    text = f"{item['instruction']} {item.get('input', '')} {item['output']}"
                    self.corpus.append(text)
                    self.metadata.append({
                        'type': 'alpaca',
                        'instruction': item['instruction'],
                        'input': item.get('input', ''),
                        'output': item['output']
                    })
        
        # Загружаем SRD
        srd_file = self.data_dir / "dnd_srd_qa.json"
        if srd_file.exists():
            with open(srd_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for item in data:
                    passages = ' '.join(item.get('passages', []))
                    text = f"{item['question']} {passages} {item['answer']}"
                    self.corpus.append(text)
                    self.metadata.append({
                        'type': 'srd',
                        'question': item['question'],
                        'answer': item['answer'],
                        'passages': item.get('passages', []),
                        'difficulty': item.get('difficulty', 'unknown')
                    })
        
        if self.corpus:
            logger.info(f"✅ Загружено {len(self.corpus)} записей из отдельных датасетов")
            self._build_index()
        else:
            logger.warning("❌ Не удалось загрузить ни один датасет")
            self.is_ready = False
    
    def _build_index(self):
        """Строит TF-IDF индекс для поиска"""
        if not self.corpus:
            self.is_ready = False
            return
        
        try:
            # Настройка векторизатора для D&D текстов
            self.vectorizer = TfidfVectorizer(
                max_features=20000,
                stop_words='english',
                ngram_range=(1, 2),
                min_df=2,
                max_df=0.85
            )
            self.matrix = self.vectorizer.fit_transform(self.corpus)
            self.is_ready = True
            logger.info("✅ TF-IDF индекс построен")
            
        except Exception as e:
            logger.error(f"Ошибка построения индекса: {e}")
            self.is_ready = False
    
    def search(self, query: str, top_k: int = 5, min_similarity: float = 0.05) -> list:
        """
        Ищет топ-k релевантных документов в датасете
        
        Args:
            query: поисковый запрос
            top_k: количество результатов
            min_similarity: минимальная схожесть для включения в результаты
        
        Returns:
            Список словарей с результатами
        """
        if not self.is_ready or not query:
            return []
        
        try:
            # Векторизуем запрос
            query_vec = self.vectorizer.transform([query])
            similarities = cosine_similarity(query_vec, self.matrix).flatten()
            
            # Получаем топ индексов
            top_indices = similarities.argsort()[-top_k:][::-1]
            
            results = []
            for idx in top_indices:
                if similarities[idx] >= min_similarity:
                    result = self.metadata[idx].copy()
                    result['similarity'] = float(similarities[idx])
                    results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Ошибка поиска: {e}")
            return []
    
    def get_context(self, query: str, top_k: int = 3) -> str:
        """
        Форматирует результаты поиска в контекст для модели
        
        Returns:
            Строка с контекстом для вставки в промпт
        """
        results = self.search(query, top_k=top_k)
        
        if not results:
            return ""
        
        context = "📚 **Из архивов Архимага (справочная информация):**\n\n"
        
        for i, res in enumerate(results, 1):
            if res.get('type') == 'alpaca':
                context += f"**{i}. {res.get('instruction', '')}**\n"
                if res.get('input'):
                    context += f"   {res['input']}\n"
                context += f"   {res.get('output', '')}\n\n"
                
            elif res.get('type') == 'srd':
                context += f"**{i}. {res.get('question', '')}**\n"
                if res.get('passages'):
                    passages_text = ' '.join(res['passages'][:2])  # Ограничиваем для краткости
                    context += f"   📖 Из правил: {passages_text[:300]}...\n"
                context += f"   ✅ Ответ: {res.get('answer', '')}\n\n"
        
        context += "---\n"
        return context
    
    def search_by_category(self, category: str, query: str, top_k: int = 3) -> list:
        """
        Ищет только в определённой категории (alpaca или srd)
        """
        if not self.is_ready:
            return []
        
        # Фильтруем метаданные по категории
        filtered_indices = [
            i for i, meta in enumerate(self.metadata) 
            if meta.get('type') == category
        ]
        
        if not filtered_indices:
            return []
        
        try:
            query_vec = self.vectorizer.transform([query])
            similarities = cosine_similarity(query_vec, self.matrix[filtered_indices]).flatten()
            
            top_indices = similarities.argsort()[-top_k:][::-1]
            
            results = []
            for idx in top_indices:
                if similarities[idx] >= 0.05:
                    result = self.metadata[filtered_indices[idx]].copy()
                    result['similarity'] = float(similarities[idx])
                    results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Ошибка поиска по категории: {e}")
            return []

# Создаём глобальный экземпляр
rag = DnDRAG()

def init_rag():
    """Инициализация RAG при запуске бота"""
    global rag
    rag.load_dataset()
    if rag.is_ready:
        logger.info("🧙‍♂️ RAG система Архимага готова!")
        print("🧙‍♂️ RAG система Архимага готова!")
    else:
        logger.warning("⚠️ RAG система не инициализирована")
        print("⚠️ RAG система не инициализирована. Запустите download_datasets.py")