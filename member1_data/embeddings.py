import numpy as np
from typing import List

class HybridEmbedder:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.use_transformers = False
        self.model = None
        self.vectorizer = None

        # Attempt to load sentence-transformers
        try:
            from sentence_transformers import SentenceTransformer
            print(f"Attempting to load sentence-transformer model: {model_name}...")
            self.model = SentenceTransformer(model_name)
            self.use_transformers = True
            print("Successfully loaded sentence-transformer.")
        except Exception as e:
            print(f"Could not load sentence-transformers ({e}). Falling back to TF-IDF.")
            from sklearn.feature_extraction.text import TfidfVectorizer
            # Using character + word n-grams for robust lexical clustering
            self.vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                stop_words="english",
                min_df=1
            )

    def embed(self, texts: List[str]) -> np.ndarray:
        """
        Embeds a list of texts into a 2D numpy array of shape (num_texts, embedding_dim).
        """
        if not texts:
            return np.empty((0, 0))

        if self.use_transformers and self.model is not None:
            try:
                embeddings = self.model.encode(texts, show_progress_bar=False)
                return np.array(embeddings)
            except Exception as e:
                print(f"Error during transformer encoding: {e}. Falling back to TF-IDF.")
                # We dynamic-import vectorizer here to make sure it's initialized if needed
                from sklearn.feature_extraction.text import TfidfVectorizer
                if self.vectorizer is None:
                    self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")

        # Fallback to TF-IDF
        tfidf_matrix = self.vectorizer.fit_transform(texts)
        return tfidf_matrix.toarray()
