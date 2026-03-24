#!/usr/bin/env python3
"""
PubMedQA 数据集处理脚本 (修正版)
来源: https://huggingface.co/datasets/qiaojin/PubMedQA
"""

import json
import gzip
from pathlib import Path
from datasets import load_dataset

SHARD_SIZE = 100000

def main():
    print("=" * 60)
    print("PubMedQA 数据集处理")
    print("=" * 60)
    
    base_dir = Path(".")
    output_dir = base_dir / "processed"
    examples_dir = base_dir / "examples"
    
    output_dir.mkdir(exist_ok=True)
    examples_dir.mkdir(exist_ok=True)
    
    print("\n📥 加载 PubMedQA 数据集...")
    
    # 定义配置和分割的映射
    configs = {
        "train": ("pqa_artificial", "train"),
        "validation": ("pqa_labeled", "validation"),
        "test": ("pqa_labeled", "test"),
    }
    
    all_stats = {}
    
    for split_name, (config, dataset_split) in configs.items():
        print(f"\n处理 {split_name} (config={config}, split={dataset_split})...")
        try:
            dataset = load_dataset("qiaojin/PubMedQA", config, split=dataset_split, streaming=True)
        except Exception as e:
            print(f"  ⚠️ {split_name} 加载失败: {e}")
            continue
        
        current_shard = []
        shard_idx = 0
        global_id = 1
        processed_count = 0
        
        for i, ex in enumerate(dataset):
            if i % 5000 == 0 and i > 0:
                print(f"  进度: {i:,} (已处理: {processed_count:,})")
            
            try:
                question = ex.get("question", "")
                context = ex.get("context", "")
                answer = ex.get("final_decision", "") or ex.get("answer", "")
                
                if not question:
                    continue
                
                text_parts = []
                if context:
                    text_parts.append(f"Context: {context}")
                text_parts.append(f"Question: {question}")
                if answer:
                    text_parts.append(f"Answer: {answer}")
                
                full_text = "\n\n".join(text_parts)
                if len(full_text.strip()) < 50:
                    continue
                
                current_shard.append({
                    "id": f"openclaw_{global_id:08d}",
                    "type": "instruction",
                    "text": full_text.strip()
                })
                global_id += 1
                processed_count += 1
                
                if len(current_shard) >= SHARD_SIZE:
                    filename = output_dir / f"pubmedqa_{split_name}_part_{shard_idx:05d}.jsonl.gz"
                    with gzip.open(filename, "wt", encoding="utf-8") as f:
                        for item in current_shard:
                            f.write(json.dumps(item, ensure_ascii=False) + "\n")
                    print(f"  💾 {filename.name} ({len(current_shard):,})")
                    shard_idx += 1
                    current_shard = []
                    
            except Exception as e:
                continue
        
        if current_shard:
            filename = output_dir / f"pubmedqa_{split_name}_part_{shard_idx:05d}.jsonl.gz"
            with gzip.open(filename, "wt", encoding="utf-8") as f:
                for item in current_shard:
                    f.write(json.dumps(item, ensure_ascii=False) + "\n")
            print(f"  💾 {filename.name} ({len(current_shard):,})")
            shard_idx += 1
        
        all_stats[split_name] = {"processed": processed_count, "shards": shard_idx}
        print(f"  ✓ {split_name}: {processed_count:,} 条")
    
    # 示例
    print("\n📄 生成示例...")
    examples = []
    if all_stats.get("train", {}).get("processed", 0) > 0:
        files = list(output_dir.glob("pubmedqa_train_*.gz"))
        if files:
            with gzip.open(files[0], "rt") as f:
                for i, line in enumerate(f):
                    if i >= 100:
                        break
                    examples.append(json.loads(line))
    
    with open(examples_dir / "examples.jsonl", "w") as f:
        for item in examples:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"  ✓ examples.jsonl ({len(examples)})")
    
    # 统计
    print("\n" + "=" * 60)
    print("📊 统计")
    print("=" * 60)
    for split, stats in all_stats.items():
        print(f"{split}: {stats['processed']:,} 条, {stats['shards']} shards")
    
    with open(base_dir / "stats.json", "w") as f:
        json.dump({"dataset": "qiaojin/PubMedQA", "splits": all_stats}, f, indent=2)
    
    print("\n✅ 完成！")

if __name__ == "__main__":
    main()
