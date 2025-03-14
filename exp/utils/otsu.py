import numpy as np

__author__ = 'Jiarui Liu'


def compute_otsu_threshold(data):
    """
    Compute the Otsu threshold manually for a given 1D array of data.
    
    Parameters:
        data (array-like): Input 1D array of numerical data.
        
    Returns:
        float: Optimal threshold value.
    """
    # Convert to NumPy array if not already
    data = np.array(data, dtype=np.float32)
    
    # Compute histogram and probabilities
    hist, bin_edges = np.histogram(data, bins=512, range=(data.min(), data.max()))
    probabilities = hist / hist.sum()  # Normalize to probabilities

    # Compute bin midpoints
    bin_mids = (bin_edges[:-1] + bin_edges[1:]) / 2  # Midpoints of bins

    # Initialize variables for tracking the optimal threshold
    max_variance = 0
    optimal_threshold = 0

    # Iterate over possible thresholds
    for threshold in bin_mids:
        # Class 1 (below threshold)
        weight1 = probabilities[bin_mids <= threshold].sum()
        if weight1 == 0:  # Avoid division by zero
            continue
        mean1 = (bin_mids[bin_mids <= threshold] * probabilities[bin_mids <= threshold]).sum() / weight1

        # Class 2 (above threshold)
        weight2 = probabilities[bin_mids > threshold].sum()
        if weight2 == 0:  # Avoid division by zero
            continue
        mean2 = (bin_mids[bin_mids > threshold] * probabilities[bin_mids > threshold]).sum() / weight2

        # Inter-class variance
        variance_between = weight1 * weight2 * (mean1 - mean2) ** 2

        # Update the maximum variance and threshold
        if variance_between > max_variance:
            max_variance = variance_between
            optimal_threshold = threshold

    return optimal_threshold
