import os
import sys
import random
from openai import OpenAI
from dotenv import load_dotenv

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust sys.path to find root app modules
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

class OpenAIEmbedder:
    def __init__(self):
        load_dotenv(os.path.join(root_dir, ".env"))
        api_key = os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(api_key=api_key)
        self.model = "text-embedding-3-small" # Standard 1536-dim embedding

    def get_embedding(self, text: str) -> list:
        """
        Generates a 1536-dimensional vector embedding for the given text.
        Falls back to a mock vector if the API call fails or is keyless.
        """
        if not text or not text.strip():
            return [0.0] * 1536

        # Standardise spacing
        text_cleaned = " ".join(text.split())

        try:
            response = self.client.embeddings.create(
                input=[text_cleaned],
                model=self.model
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"OpenAI Embedding API call failed: {e}. Generating mock vector.")
            return self._generate_mock_vector(text_cleaned)

    def _generate_mock_vector(self, text: str) -> list:
        """Generates a reproducible mock 1536-dim vector based on text hash for offline testing."""
        # Simple seed based on string hash
        text_hash = sum(ord(c) for c in text)
        random.seed(text_hash)
        
        # Build 1536-dimensional normalized vector
        vector = [random.uniform(-1.0, 1.0) for _ in range(1536)]
        
        # Normalize vector
        magnitude = sum(x*x for x in vector) ** 0.5
        if magnitude > 0:
            vector = [x / magnitude for x in vector]
            
        return vector

if __name__ == "__main__":
    print("=== Testing OpenAI Embedder ===")
    embedder = OpenAIEmbedder()
    emb = embedder.get_embedding("73rd Constitutional Amendment Act")
    print(f"Vector dimensions: {len(emb)}")
    print(f"Sample values (first 5 elements): {emb[:5]}")
