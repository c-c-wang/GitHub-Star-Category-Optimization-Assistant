import pandas as pd
import config
from langfuse.openai import openai
import threading
import time
from tqdm import tqdm
import concurrent.futures
import json
import os
import logging
import sys
# Env variables are loaded in config.py

#获取env环境变量
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY")
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY")
LANGFUSE_BASE_URL = os.getenv("LANGFUSE_BASE_URL")



# --- Logging Configuration ---
# Create a custom logger
logger = logging.getLogger("RepoClassifier")
logger.setLevel(logging.DEBUG)

# Create handlers
c_handler = logging.StreamHandler(sys.stdout)
f_handler = logging.FileHandler('classifier.log', encoding='utf-8')

c_handler.setLevel(logging.INFO)
f_handler.setLevel(logging.DEBUG)

# Create formatters and add it to handlers
log_format = logging.Formatter('%(asctime)s - %(threadName)s - %(levelname)s - %(message)s')
c_handler.setFormatter(log_format)
f_handler.setFormatter(log_format)

# Add handlers to the logger
logger.addHandler(c_handler)
logger.addHandler(f_handler)

# --- API Key Management ---
class APIKeyManager:
    def __init__(self, keys):
        self.keys = keys
        self.lock = threading.Lock()
        self.current_index = 0
        self.invalid_keys = set()

    def get_key(self):
        with self.lock:
            # Simple round-robin, skipping known invalid keys
            start_index = self.current_index
            while True:
                key = self.keys[self.current_index]
                self.current_index = (self.current_index + 1) % len(self.keys)
                
                if key not in self.invalid_keys:
                    return key
                
                # If we've looped through all keys and they are all invalid
                if self.current_index == start_index:
                    raise Exception("All API keys are marked as invalid.")

    def mark_invalid(self, key):
        with self.lock:
            self.invalid_keys.add(key)
            logger.warning(f"Key ending in ...{key[-4:]} marked as invalid.")

key_manager = APIKeyManager(config.API_KEYS)

# --- LLM Interaction ---
def get_classification(repo_data, all_categories=None):
    """
    Classifies a repository with retry logic for rate limits and auth errors.
    """
    name = repo_data.get('Repository Name', 'Unknown')
    description = repo_data.get('Description', '')
    # Truncate Readme to avoid excessive tokens
    readme = str(repo_data.get('Readme Content', ''))[:3000]

    if all_categories:
        categories_str = ", ".join(all_categories)
        prompt = config.PASS2_SYSTEM_PROMPT_TEMPLATE.replace("{categories}", categories_str)
        pass_name = "Pass 2"
    else:
        prompt = config.SYSTEM_PROMPT_TEMPLATE
        pass_name = "Pass 1"

    user_content = f"Repo Name: {name}\nDescription: {description}\nReadme Snippet: {readme}\n\nClassify this."

    max_retries = len(config.API_KEYS) * 2
    attempt = 0
    
    while attempt < max_retries:
        try:
            api_key = key_manager.get_key()
            client = openai.OpenAI(
                api_key=api_key,
                base_url=config.API_BASE_URL
            )
            
            logger.debug(f"[{pass_name}] Classifying '{name}' using key ...{api_key[-4:]} (Attempt {attempt+1})")

            response = client.chat.completions.create(
                model=config.MODEL_NAME,
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": user_content}
                ],
                temperature=config.TEMPERATURE,
                max_tokens=64
            )
            
            category = response.choices[0].message.content.strip()
            category = category.replace('.', '').strip()
            logger.info(f"[{pass_name}] '{name}' -> '{category}'")
            return category

        except Exception as e:
            error_msg = str(e)
            if "401" in error_msg or "authentication" in error_msg.lower():
                logger.error(f"Auth error with key ...{api_key[-4:]}: {error_msg}. Marking invalid.")
                key_manager.mark_invalid(api_key)
            elif "429" in error_msg or "rate limit" in error_msg.lower():
                logger.warning(f"Rate limit hit with key ...{api_key[-4:]}. Rotating. Error: {error_msg}")
                time.sleep(1) # Slight backoff
            else:
                logger.error(f"Error classifying {name}: {e}")
                if "404" in error_msg: 
                    return "Error: Model Not Found"
            
            attempt += 1
            
    logger.error(f"Max retries exceeded for {name}")
    return "Error: Max Retries Exceeded"

# --- Main Logic ---
def main():
    logger.info("Loading CSV...")
    try:
        df = pd.read_csv(config.INPUT_CSV)
    except FileNotFoundError:
        logger.critical(f"Error: Could not find {config.INPUT_CSV}")
        return

    logger.info(f"Loaded {len(df)} repositories.")

    if config.DEBUG_MODE:
        logger.info(f"DEBUG MODE ENABLED: Limiting to first {config.DEBUG_LIMIT} rows.")
        df = df.head(config.DEBUG_LIMIT)

    # --- Pass 1 ---
    logger.info("Starting Pass 1: Initial Classification...")
    pass1_results = []
    
    # Use ThreadPoolExecutor for concurrency
    with concurrent.futures.ThreadPoolExecutor(max_workers=config.MAX_WORKERS) as executor:
        # Prepare futures
        futures = {executor.submit(get_classification, row): index for index, row in df.iterrows()}
        
        results_map = {}
        # Tqdm writes to stderr, logging writes to stdout/file. They might interleave.
        for future in tqdm(concurrent.futures.as_completed(futures), total=len(futures), desc="Pass 1"):
            index = futures[future]
            try:
                category = future.result()
                results_map[index] = category
            except Exception as e:
                logger.error(f"Unexpected error in thread for index {index}: {e}")
                results_map[index] = "Error"

    # Assign results back to DF order
    df['Category_Pass1'] = [results_map.get(i, 'Error') for i in range(len(df))]
    
    # Save Pass 1
    df.to_csv(config.OUTPUT_PASS1, index=False)
    logger.info(f"Pass 1 complete. Saved to {config.OUTPUT_PASS1}")

    # --- Pass 2 ---
    logger.info("Extracting unique categories for Pass 2...")
    unique_categories = sorted(list(set(df['Category_Pass1'].dropna().unique())))
    unique_categories = [c for c in unique_categories if c not in ['Error', 'Unclassified']]
    
    logger.info(f"Found {len(unique_categories)} unique categories: {unique_categories[:10]}...")

    logger.info("Starting Pass 2: Optimization...")
    
    results_map_pass2 = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=config.MAX_WORKERS) as executor:
        futures = {executor.submit(get_classification, row, unique_categories): index for index, row in df.iterrows()}
        
        for future in tqdm(concurrent.futures.as_completed(futures), total=len(futures), desc="Pass 2"):
            index = futures[future]
            try:
                category = future.result()
                results_map_pass2[index] = category
            except Exception as e:
                 logger.error(f"Unexpected error in thread for index {index}: {e}")
                 results_map_pass2[index] = "Error"

    df['Category'] = [results_map_pass2.get(i, 'Error') for i in range(len(df))]
    
    # Filter columns as requested by user
    # "分类、repo 名称、repo url" corresponding to 'Category', 'Repository Name', 'URL'
    final_df = df[['Category', 'Repository Name', 'URL']]
    
    final_df.to_csv(config.OUTPUT_FINAL, index=False)
    logger.info(f"Pass 2 complete. Final results saved to {config.OUTPUT_FINAL}")

if __name__ == "__main__":
    main()
