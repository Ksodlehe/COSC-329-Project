import re
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

class BloomGraph:
    def __init__(self):
        return
    
    def pie(csv_path, save_path, title, show):
            df = pd.read_csv(csv_path)
            fig, ax = plt.subplots(figsize=(8, 8))
    
            ax.pie(
                df["share"],
                labels=df["levels"],
                autopct="%1.1f%%",
                startangle=90,
                counterclock=False,
                pctdistance=0.8,
                textprops={"fontsize": 12},
                wedgeprops={"edgecolor": "white", "linewidth": 1.5},
            )
            
            ax.set_title(title, fontsize=14, fontweight="bold", pad=15)
    
            fig.tight_layout()
        
            if save_path:
                fig.savefig(save_path, dpi=200, bbox_inches="tight")
            if show:
                plt.show()
            else:
                plt.close(fig)
            return

    @staticmethod
    def trend(folder, file_names, save_path, title, show):
        pairs = sorted(file_names, key=lambda pair: int(pair[1]))
        counts = [int(count) for _, count in pairs]
    
        frames = []
        for f, _ in pairs:
            df = pd.read_csv(f"{folder}/{f}.csv").set_index("levels")["questions"]
            frames.append(df / df.sum() * 100)
    
        # rows = question counts, columns = levels (keeps the CSV's level order)
        data = pd.concat(frames, axis=1).T
        data.index = counts
    
        fig, ax = plt.subplots(figsize=(10, 6))
        for level in data.columns:
            ax.plot(data.index, data[level], marker="o", linewidth=2, label=level)
    
        ax.set_xscale("log")  # sizes grow by 10x, so log spacing is even
        ax.set_xticks(counts)
        ax.set_xticklabels([f"{c:,}" for c in counts])
        ax.set_xlabel("Number of questions", fontsize=12)
        ax.set_ylabel("Share of questions (%)", fontsize=12)
        ax.set_title(title, fontsize=14, fontweight="bold", pad=15)
        ax.grid(True, alpha=0.3)
        ax.legend(title="Bloom level", loc="center left", bbox_to_anchor=(1, 0.5))
        fig.tight_layout()
    
        if save_path:
            fig.savefig(save_path, dpi=200, bbox_inches="tight")
        if show:
            plt.show()
        else:
            plt.close(fig)
        return