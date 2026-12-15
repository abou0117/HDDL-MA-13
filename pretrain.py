import argparse

from src.data import get_train_val
from src.models import build_model
from src.train import fit, get_device, set_seed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", default="resnet18")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=200)
    parser.add_argument("--lr", type=float, default=0.1)
    parser.add_argument("--batch_size", type=int, default=128)
    parser.add_argument("--subset", type=int, default=None, help="nb d'images de train (tests rapides)")
    parser.add_argument("--num_workers", type=int, default=4)
    args = parser.parse_args()

    set_seed(args.seed)
    device = get_device()
    print(f"device : {device}")

    # données propres (crop + flip seulement)
    train_loader, val_loader = get_train_val("clean", args.batch_size, num_workers=args.num_workers,
                                             n_train=args.subset)
    model = build_model(args.arch).to(device)

    # critère de sélection : accuracy propre sur la validation
    fit(model, train_loader, val_loader, args.epochs, args.lr, device,
        run_name=f"pretrain_s{args.seed}",
        best_path=f"checkpoints/M_{args.arch}_s{args.seed}.pt",
        extra_config={"args": vars(args), "criterion": "val_clean_acc"})


if __name__ == "__main__":
    main()
