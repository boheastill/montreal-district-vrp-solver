import os
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

def main():
    # File paths
    baseline_path = 'baseline_day1.png'
    optimized_path = 'optimized_day1.png'
    
    if not os.path.exists(baseline_path) or not os.path.exists(optimized_path):
        print("Error: Source images not found.")
        return
        
    print("Loading route maps...")
    img1 = mpimg.imread(baseline_path)
    img2 = mpimg.imread(optimized_path)
    
    # Create side-by-side plot
    # Wide layout (16:8 aspect ratio)
    fig, axes = plt.subplots(1, 2, figsize=(16, 8), dpi=150)
    
    # Left: Old System (Backtracking)
    axes[0].imshow(img1)
    axes[0].set_title("OLD SYSTEM: Chaotic Backtracking (Commute-Home Loop)", fontsize=18, color="#e53e3e", pad=15, fontweight="bold")
    axes[0].axis('off')
    
    # Right: New System (District Contiguity & Open VRP)
    axes[1].imshow(img2)
    axes[1].set_title("NEW SYSTEM: Clean District-by-District Progression", fontsize=18, color="#38a169", pad=15, fontweight="bold")
    axes[1].axis('off')
    
    # Tight layout with nice margins
    plt.tight_layout()
    
    output_filename = 'route_comparison_preview.png'
    plt.savefig(output_filename, bbox_inches='tight', facecolor='white')
    print(f"Successfully generated side-by-side preview at: {output_filename}")

if __name__ == '__main__':
    main()
