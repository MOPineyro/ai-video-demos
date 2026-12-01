[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MOPineyro/ai-video-demos/blob/main/00-toy-diffusion/toy_diffusion.ipynb)

# 00 Toy diffusion

A small PyTorch network learns to turn random noise into 2,000 points shaped like two half-moons. It's the toy from the talk, in the same three steps. The script adds noise to the data, trains the network to predict that noise, then generates new points: it starts with pure noise and subtracts the predicted noise step by step. It needs no API key and downloads nothing.

The settings match the slides: 2,000 points, 100 noise steps, an MLP (a basic neural network) with three hidden layers of 128 units, and 4,000 training batches of 256 points each. The script adds noise with `x_t = sqrt(alpha_bar_t) * x_0 + sqrt(1 - alpha_bar_t) * eps`, and the loss is the mean squared error between the real noise and the network's guess.

## Run

Click the badge above to open `toy_diffusion.ipynb` in Colab, then pick Runtime > Run all. Colab already has PyTorch and matplotlib. To run the script on your own machine:

```bash
pip install torch matplotlib
python3 toy_diffusion.py   # from inside this folder
```

Training and sampling finish in a few seconds on a laptop CPU. The script saves five figures next to itself: `fig_data.png`, `fig_noised.png`, `fig_samples.png`, `fig_denoise_steps.png` and `fig_trajectory.png`. The notebook shows the same five under its cells.

## What's simplified

- A sample here is one point, which is two numbers, and there's no prompt. A video model's sample is a whole clip, and a prompt steers every step.
- The toy's 100 steps stop while some of the data is still in the mix: alpha-bar ends near 0.36. Full-size models keep adding noise until almost nothing else is left.
- Video models run this loop on compressed latents instead of pixels. An autoencoder shrinks the clip first, and the network is a large transformer that looks across space and time.
- Keeping identity, lighting and physics steady across every frame is the hard part of video, and this toy doesn't show it.
