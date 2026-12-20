"""Paste regions of an AI-edited image back onto the original, pixel-aligned.

The AI edit may re-frame, rescale or shift the picture, so we register it to the
original with SIFT + RANSAC homography, warp it into the original's coordinates,
colour-match it to the original around each patch, and blend it in only inside
the given boxes (feathered). Everything outside the boxes stays original.

usage: python composite_patch.py ORIG EDIT OUT "x0,y0,x1,y1" ["x0,y0,x1,y1" ...]
"""
import sys

import cv2
import numpy as np


def register(orig, edit, keep_mask):
    sift = cv2.SIFT_create(8000)
    g1 = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(edit, cv2.COLOR_BGR2GRAY)
    k1, d1 = sift.detectAndCompute(g1, keep_mask)
    k2, d2 = sift.detectAndCompute(g2, None)
    m = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    good = [a for a, b in m if a.distance < 0.75 * b.distance]
    src = np.float32([k2[g.trainIdx].pt for g in good])
    dst = np.float32([k1[g.queryIdx].pt for g in good])
    H, inl = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
    print(f"matches={len(good)} inliers={int(inl.sum())}")
    return H


def main():
    orig_p, edit_p, out_p, *boxes = sys.argv[1:]
    orig = cv2.imread(orig_p)
    edit = cv2.imread(edit_p)
    h, w = orig.shape[:2]

    mask = np.zeros((h, w), np.uint8)
    for b in boxes:
        x0, y0, x1, y1 = map(int, b.split(","))
        mask[max(y0, 0):min(y1, h), max(x0, 0):min(x1, w)] = 255

    keep = cv2.bitwise_not(cv2.dilate(mask, np.ones((25, 25), np.uint8)))
    H = register(orig, edit, keep)
    warped = cv2.warpPerspective(edit, H, (w, h), flags=cv2.INTER_LANCZOS4,
                                 borderMode=cv2.BORDER_REPLICATE)

    # colour-match: per-channel gain/offset fitted on a ring around the patches
    ring = cv2.dilate(mask, np.ones((61, 61), np.uint8)) & ~mask
    o = orig[ring > 0].astype(np.float64)
    e = warped[ring > 0].astype(np.float64)
    out_w = warped.astype(np.float64)
    for c in range(3):
        a, b = np.polyfit(e[:, c], o[:, c], 1)
        out_w[..., c] = out_w[..., c] * a + b
    warped = np.clip(out_w, 0, 255)

    alpha = cv2.GaussianBlur(mask.astype(np.float64) / 255.0, (0, 0), 6)[..., None]
    res = orig.astype(np.float64) * (1 - alpha) + warped * alpha
    cv2.imwrite(out_p, np.clip(res, 0, 255).astype(np.uint8))
    cv2.imwrite(out_p.rsplit(".", 1)[0] + "_warped.png", warped.astype(np.uint8))
    print("wrote", out_p)


if __name__ == "__main__":
    main()
