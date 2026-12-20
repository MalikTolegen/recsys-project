"""The TORS score model (LightGCL) and ranker (NCF), reused from the released code.

The model classes are imported unchanged from external/risk-controlling-recommender-systems;
only device handling is adapted so they run on a CPU-only torch build (the released
train_func calls `.cuda(...)` on every batch).

License: GPL-3.0, as the released code (github.com/geektoni/risk-controlling-recommender-systems).
"""
import sys

import numpy as np
import torch
from tqdm import tqdm

from tcrc.paths import TORS_REPO

_METHODS = TORS_REPO / "methods"
if str(_METHODS) not in sys.path:
    sys.path.insert(0, str(_METHODS))

from LightGCL.dataloader import LightGCLDataLoader  # noqa: E402
from LightGCL.model import LightGCL  # noqa: E402
from NCF.model import RankerNN  # noqa: E402

__all__ = ["LightGCLCPU", "LightGCLDataLoader", "RankerNN"]


class LightGCLCPU(LightGCL):
    """LightGCL with the released train_func, minus the hard-coded CUDA transfers."""

    def train_func(self, train_loader, epoch, max_steps=None):
        epoch_loss, steps = 0.0, 0
        train_loader.dataset.neg_sampling()
        total = len(train_loader) if max_steps is None else min(max_steps, len(train_loader))
        for uids, pos, neg in tqdm(train_loader, total=total, desc=f"epoch {epoch}", mininterval=30):
            uids, pos, neg = uids.long(), pos.long(), neg.long()
            iids = torch.concat([pos, neg], dim=0)
            self.optimizer.zero_grad()
            loss, _, _ = self(uids, iids, pos, neg)
            loss.backward()
            self.optimizer.step()
            epoch_loss += loss.item()
            steps += 1
            if max_steps is not None and steps >= max_steps:
                break
        return epoch_loss / max(steps, 1)

    @torch.no_grad()
    def score_pairs(self, users, items, batch=1_000_000):
        """E_u[u] . E_i[i], the value the released predict() returns for pairs not in training."""
        users = torch.as_tensor(np.asarray(users), dtype=torch.long)
        items = torch.as_tensor(np.asarray(items), dtype=torch.long)
        out = torch.empty(len(users), dtype=torch.float32)
        for s in range(0, len(users), batch):
            out[s:s + batch] = (self.E_u[users[s:s + batch]] * self.E_i[items[s:s + batch]]).sum(1)
        return out.numpy()
