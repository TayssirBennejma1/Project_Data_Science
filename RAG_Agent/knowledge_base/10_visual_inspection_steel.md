---
doc_id: KB10
title: Automated visual inspection of steel surface defects with CNNs
category: industrial_analytics
technologies: [CNN, Computer vision, NEU dataset, Edge AI]
level: intermediate
year: 2026
source: Course notes - Big Data option, based on Song & Yan (2013) NEU surface defect database
author: Group project team
language: en
---

# Automated visual inspection of steel surface defects

## Context
In hot-rolled steel strip production, the strip moves at several metres per second. Manual
inspection is tiring, subjective and misses defects. **Automated visual inspection** uses line-scan
cameras and lighting above the strip, and a computer-vision model classifies each image patch.
A single line can produce several terabytes of images per day, which makes it a Big Data problem
(volume and velocity).

## The NEU surface defect database
The NEU database from Northeastern University (Song and Yan, 2013) is the reference benchmark.
It contains **1,800 grayscale images of 200 x 200 pixels**, with **300 images for each of 6 classes**:
1. **Crazing (Cr)**: a network of fine, short cracks on the surface.
2. **Inclusion (In)**: non-metallic particles trapped in the steel, appearing as dark spots or
   elongated streaks.
3. **Patches (Pa)**: large irregular darker areas.
4. **Pitted surface (PS)**: many small pits or holes, often clustered.
5. **Rolled-in scale (RS)**: iron oxide scale pressed into the surface during rolling, appearing as
   flaky irregular marks.
6. **Scratches (Sc)**: long thin lines caused by mechanical contact.
The difficulty comes from high intra-class variation and inter-class similarity (e.g. inclusion vs
pitted surface vs rolled-in scale), plus illumination changes.

## Why CNNs
Convolutional neural networks learn local texture and shape features automatically through
convolution kernels shared over the whole image (weight sharing, translation equivariance), followed
by pooling layers that add robustness to small shifts. Compared to hand-crafted features (LBP, GLCM,
HOG + SVM), CNNs reach higher accuracy, typically above 95 % on NEU with small architectures and
above 99 % with transfer learning (ResNet, EfficientNet pre-trained on ImageNet).

## Good practices
- Stratified train/test split (e.g. 70/30) or k-fold cross-validation (e.g. 3-fold) to estimate
  performance reliably on a small dataset.
- Data augmentation with flips and rotations, since a defect class does not depend on orientation.
- Monitor training and test error per epoch to detect overfitting (training error keeps falling while
  test error rises); use dropout, weight decay, batch normalization or early stopping.
- Report the confusion matrix, not only accuracy, to see which defect classes are confused.
- For deployment, run the model on an edge device next to the line and send only defect events and
  statistics to the data platform.

## Integration with the plant data platform
Each detected defect is published as an event (timestamp, line, coil id, defect class, confidence,
position) to MQTT or Kafka, stored in the lakehouse, and aggregated in the gold layer to compute the
defect rate per coil, per line and per shift, which feeds the **quality** factor of the OEE.
