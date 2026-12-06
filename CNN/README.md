# Part 1 – CNN for industrial steel-surface defect classification (Big Data option)

## Goal
Classify images of hot-rolled steel strip surfaces into 6 defect classes, the industrial use case of
automated visual inspection on a production line:
`crazing, inclusion, patches, pitted_surface, rolled-in_scale, scratches`.

## Dataset (requirement 1 & 6: industrial images)
* `generate_dataset.py` **generates** 1,800 grayscale images (300 per class, 128×128) that reproduce the
  6 classes of the public **NEU surface defect database** (Northeastern University, 1,800 images, 200×200).
  Each image is a metal background (rolling-direction grain, uneven illumination, noise) + one procedurally
  drawn defect + random nuisances (flips, blur, contrast, brightness, sensor noise). Several classes look
  alike (inclusion / pitted surface / rolled-in scale, crazing / scratches), so the task is not trivial.
* **Real data**: the original NEU dataset (Kaggle / IEEE DataPort, login required) can be used without any code
  change: put it as `data/NEU/<class_name>/*.bmp` and run `python train.py --data_dir data/NEU`.

`outputs/dataset_samples.png` shows 4 examples per class (columns in the order above).

## Installation
```
pip install -r requirements.txt
python generate_dataset.py            # creates data/steel_defects/<class>/*.png
python train.py                       # trains with config.json
```

## Split (requirement 2)
* `"split_mode": "holdout"` → **stratified 70 % training / 30 % test** (1,260 / 540 images).
* `"split_mode": "kfold"`  → **stratified 3-fold cross-validation**: 3 runs, each fold is the test set once,
  the final accuracy is the **mean (± std) of the 3 runs**.

## Parameterised training (requirement 5)
Every setting of `config.json` can be changed in the file **or on the command line** (the CLI wins):

| Group | Parameters |
|---|---|
| Data | `--data_dir --img_size --grayscale --augment` |
| Split | `--split_mode holdout/kfold --train_ratio --k_folds --seed` |
| Architecture | `--conv_channels 16 32 64 --kernel_size --use_batchnorm --pool_size --fc_units --dropout --activation` |
| Optimisation | `--epochs --batch_size --optimizer adam/sgd/rmsprop --learning_rate --momentum --weight_decay` |

Examples:
```
python train.py --split_mode kfold --k_folds 3
python train.py --epochs 25 --batch_size 64 --optimizer sgd --learning_rate 0.01
python train.py --conv_channels 8 16 --kernel_size 5 --fc_units 64 --dropout 0.5 --use_batchnorm false
python train.py --img_size 96 --train_ratio 0.8 --activation leaky_relu --output_dir outputs_exp2
```

## Architecture and number of parameters (requirement 3)
Default model (input 1×64×64):

```
[Conv 3×3 'same' → BatchNorm → ReLU → MaxPool 2×2] × 3  (16, 32, 64 filters)
→ Flatten (64×8×8 = 4096) → Dense 128 → ReLU → Dropout 0.3 → Dense 6 (softmax in the loss)
```

| Layer | Output | Formula | Parameters |
|---|---|---|---|
| Conv1 3×3, 1→16 | 16×64×64 | (3·3·1 + 1)·16 | 160 |
| BatchNorm 16 | | 2·16 (γ, β) | 32 |
| MaxPool | 16×32×32 | – | 0 |
| Conv2 3×3, 16→32 | 32×32×32 | (3·3·16 + 1)·32 | 4,640 |
| BatchNorm 32 | | 2·32 | 64 |
| MaxPool | 32×16×16 | – | 0 |
| Conv3 3×3, 32→64 | 64×16×16 | (3·3·32 + 1)·64 | 18,496 |
| BatchNorm 64 | | 2·64 | 128 |
| MaxPool | 64×8×8 | – | 0 |
| Dense 4096→128 | 128 | (4096 + 1)·128 | 524,416 |
| Dense 128→6 | 6 | (128 + 1)·6 | 774 |
| **Total (trainable)** | | | **548,710** |

* Conv layer: `(k·k·C_in + 1)·C_out` (the +1 is the bias of each filter; weights are shared over the image).
* Dense layer: `(n_in + 1)·n_out`.
* BatchNorm: `2·C` trainable (γ, β); it also stores `2·C` non-trainable running mean/variance.
* Pooling, ReLU, Flatten, Dropout: 0 parameters.
* 'same' padding (`padding = k//2`) keeps the spatial size; each 2×2 max-pool divides it by 2:
  64 → 32 → 16 → 8. 95 % of the parameters are in the first dense layer, which is why the flatten size matters.

The table is printed at each run and saved to `outputs/parameters.txt` (it updates automatically when the
architecture is changed).

## Curves: epochs and iterations (requirement 4)
* 1 **iteration** = 1 mini-batch weight update; 1 **epoch** = one pass over the training set.
* iterations / epoch = ceil(N_train / batch_size) = ceil(1260 / 32) = **40**; 15 epochs → **600 iterations**.

`outputs/curves.png`: left = training error and test error (1 − accuracy) vs epochs, with a second x-axis in
iterations; right = mini-batch loss at every iteration + train/test loss at the end of each epoch.
The title shows epochs, batch size, iterations/epoch, total iterations and the train/test sizes.
In k-fold mode: `curves_fold{i}.png` for each fold and `curves_kfold_mean.png` (mean ± std).

## Results (default config, CPU)
| Setting | Test accuracy |
|---|---|
| Hold-out 70/30, 15 epochs (600 iterations) | **93.1 %** (training error 3.3 %, test error 6.9 %) |
| 3-fold CV, 10 epochs | **87.1 % ± 3.2 %** (86.3 / 91.3 / 83.5) |

Main confusions (`outputs/confusion_matrix.png`): scratches ↔ crazing (both are thin lines) and
rolled-in scale ↔ inclusion (both are dark elongated marks), as in the real NEU dataset.

## Files
| File | Role |
|---|---|
| `generate_dataset.py` | synthetic industrial image generator |
| `config.json` | all parameters and hyper-parameters |
| `model.py` | parameterised CNN + parameter count with formulas |
| `train.py` | data loading, 70/30 or 3-fold split, training, curves, confusion matrix, results.json |
| `outputs/` | plots, `parameters.txt`, `results.json`, `model.pt` |

## Why these choices (defense notes)
* **Convolutions** instead of dense layers on pixels: local receptive fields + weight sharing → far fewer
  parameters (Conv1 has 160 weights vs 4096·128 for a dense layer) and translation equivariance, ideal for
  textures and defects that can appear anywhere.
* **Max-pooling**: reduces the spatial size (and the computation), adds robustness to small shifts.
* **ReLU**: no vanishing gradient for positive inputs, cheap to compute.
* **BatchNorm**: normalises activations per mini-batch → faster, more stable training, allows a higher learning rate.
* **Dropout 0.3 + weight decay 1e-4**: regularisation against overfitting (the dense layer has 524k parameters for 1,260 images).
* **Data augmentation (flips)**: a defect's class does not depend on its orientation → more varied training data.
* **Cross-entropy + softmax**: standard loss for multi-class classification.
* **Adam** (lr 1e-3): adaptive learning rate per parameter, converges quickly without tuning; SGD + momentum is available for comparison.
* **Stratified split**: every class keeps the same proportion in train and test.
* **3-fold CV**: on a small dataset a single split is noisy; averaging 3 runs gives a more reliable estimate.
* Standardisation of pixels (zero mean, unit variance) helps optimisation.
