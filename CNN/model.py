import torch
import torch.nn as nn

ACTIVATIONS = {"relu": nn.ReLU, "leaky_relu": nn.LeakyReLU, "elu": nn.ELU, "tanh": nn.Tanh}


class SteelCNN(nn.Module):

    def __init__(self, in_channels, num_classes, img_size, conv_channels=(16, 32, 64), kernel_size=3,
                 use_batchnorm=True, pool_size=2, fc_units=128, dropout=0.3, activation="relu"):
        super().__init__()
        act = ACTIVATIONS[activation]
        layers, c_in, side = [], in_channels, img_size
        for c_out in conv_channels:
            layers.append(nn.Conv2d(c_in, c_out, kernel_size, padding=kernel_size // 2))
            if use_batchnorm:
                layers.append(nn.BatchNorm2d(c_out))
            layers += [act(), nn.MaxPool2d(pool_size)]
            c_in, side = c_out, side // pool_size
        self.features = nn.Sequential(*layers)
        self.flat_dim = c_in * side * side
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(self.flat_dim, fc_units), act(), nn.Dropout(dropout),
            nn.Linear(fc_units, num_classes),
        )

    def forward(self, x):
        return self.classifier(self.features(x))


def build_model(cfg, in_channels, num_classes):
    return SteelCNN(in_channels, num_classes, cfg["img_size"], cfg["conv_channels"], cfg["kernel_size"],
                    cfg["use_batchnorm"], cfg["pool_size"], cfg["fc_units"], cfg["dropout"], cfg["activation"])


def parameter_table(model, in_channels, img_size):
    rows, total = [], 0
    x = torch.zeros(1, in_channels, img_size, img_size)
    for m in list(model.features) + list(model.classifier):
        shape_in = tuple(x.shape[1:])
        x = m(x)
        shape_out = tuple(x.shape[1:])
        n = sum(p.numel() for p in m.parameters() if p.requires_grad)
        if isinstance(m, nn.Conv2d):
            k = m.kernel_size[0]
            formula = f"(k*k*C_in + 1)*C_out = ({k}*{k}*{m.in_channels} + 1)*{m.out_channels}"
        elif isinstance(m, nn.BatchNorm2d):
            formula = f"2*C (gamma, beta) = 2*{m.num_features}"
        elif isinstance(m, nn.Linear):
            formula = f"(n_in + 1)*n_out = ({m.in_features} + 1)*{m.out_features}"
        else:
            formula = "0 (no weights)"
        rows.append((type(m).__name__, shape_in, shape_out, n, formula))
        total += n
    return rows, total


def format_table(rows, total):
    lines = [f"{'Layer':<12}{'Input':<16}{'Output':<16}{'#Params':>10}   Formula", "-" * 100]
    for name, si, so, n, f in rows:
        lines.append(f"{name:<12}{str(si):<16}{str(so):<16}{n:>10,}   {f}")
    lines += ["-" * 100, f"{'TOTAL trainable parameters':<44}{total:>10,}"]
    return "\n".join(lines)
