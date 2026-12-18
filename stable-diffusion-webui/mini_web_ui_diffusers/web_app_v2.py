# app.py
# Run with: python app.py
# Install deps: pip install flask diffusers transformers accelerate torch

from flask import Flask, request, render_template_string, send_file
from diffusers import StableDiffusionPipeline, DPMSolverMultistepScheduler
import torch
import io
import base64
import time
import os

app = Flask(__name__)

#  Configuration 
MODEL_ID = "dreamlike-art/dreamlike-anime-1.0"

# dreamlike-art/dreamlike-photoreal-2.0
# dreamlike-art/dreamlike-photoreal-1.0
# dreamlike-art/dreamlike-anime-1.0
# dreamlike-art/dreamlike-anime-1.0
# dreamlike-art/dreamlike-diffusion-1.0
# Umranz/SD1.5-Uncensored-Photoreal
# stabilityai/stable-diffusion-xl-base-1.0
# black-forest-labs/FLUX.2-klein-4B
# stabilityai/sdxl-turbo
# stabilityai/stable-diffusion-3.5-medium
# wavymulder/portraitplus


# or "runwayml/stable-diffusion-v1-5"  
# stable-diffusion-v1-5/stable-diffusion-v1-5
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE = torch.float16 if DEVICE == "cuda" else torch.float32

#  Load Pipeline (loaded once at startup) 
print(f"Loading model on {DEVICE}...")
pipe = StableDiffusionPipeline.from_pretrained(
    MODEL_ID,
    torch_dtype=DTYPE,
    safety_checker=None,
)
pipe = pipe.to(DEVICE)

pipe.scheduler = DPMSolverMultistepScheduler.from_config(
    pipe.scheduler.config,
    use_karras_sigmas=True,
    algorithm_type="dpmsolver++",
)

# Optional: enable attention slicing for lower VRAM usage
pipe.enable_attention_slicing()

print("Model loaded successfully!")

#  HTML Template 
TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Diffusers Web UI</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0a0a0f;
            color: #e0e0e0;
            min-height: 100vh;
        }

        .container {
            max-width: 900px;
            margin: 0 auto;
            padding: 2rem;
        }

        header {
            text-align: center;
            padding: 2rem 0 3rem;
        }

        header h1 {
            font-size: 2.5rem;
            background: linear-gradient(135deg, #7c3aed, #06b6d4);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.5rem;
        }

        header p {
            color: #888;
            font-size: 1.1rem;
        }

        .card {
            background: #141420;
            border: 1px solid #2a2a3a;
            border-radius: 16px;
            padding: 2rem;
            margin-bottom: 2rem;
        }

        .form-group {
            margin-bottom: 1.5rem;
        }

        label {
            display: block;
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: #c0c0d0;
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        textarea, input[type="text"], input[type="number"], select {
            width: 100%;
            padding: 0.85rem 1rem;
            background: #1a1a2e;
            border: 1px solid #333350;
            border-radius: 10px;
            color: #e0e0e0;
            font-size: 1rem;
            transition: border-color 0.2s;
            font-family: inherit;
        }

        textarea:focus, input:focus, select:focus {
            outline: none;
            border-color: #7c3aed;
        }

        textarea {
            resize: vertical;
            min-height: 100px;
        }

        .row {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1rem;
        }

        .row-3 {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 1rem;
        }

        button[type="submit"] {
            width: 100%;
            padding: 1rem;
            background: linear-gradient(135deg, #7c3aed, #6d28d9);
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 1.1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
            letter-spacing: 0.02em;
        }

        button[type="submit"]:hover {
            transform: translateY(-1px);
            box-shadow: 0 8px 25px rgba(124, 58, 237, 0.35);
        }

        button[type="submit"]:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none;
            box-shadow: none;
        }

        .result-area {
            text-align: center;
        }

        .result-area img {
            max-width: 100%;
            border-radius: 12px;
            border: 1px solid #2a2a3a;
            margin-top: 1rem;
        }

        .loading {
            display: none;
            text-align: center;
            padding: 3rem;
        }

        .loading.active { display: block; }

        .spinner {
            width: 48px;
            height: 48px;
            border: 4px solid #2a2a3a;
            border-top-color: #7c3aed;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
            margin: 0 auto 1rem;
        }

        @keyframes spin { to { transform: rotate(360deg); } }

        .error {
            background: #2a1020;
            border: 1px solid #5a2040;
            color: #f87171;
            padding: 1rem;
            border-radius: 10px;
            margin-top: 1rem;
            display: none;
        }

        .error.active { display: block; }

        .meta {
            margin-top: 0.75rem;
            font-size: 0.85rem;
            color: #666;
        }

        @media (max-width: 600px) {
            .row, .row-3 { grid-template-columns: 1fr; }
            .container { padding: 1rem; }
            header h1 { font-size: 1.8rem; }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🎨 Diffusers Web UI</h1>
            <p>Generate images with Stable Diffusion</p>
        </header>

        <div class="card">
            <form id="genForm" method="POST" action="/generate">
                <div class="form-group">
                    <label for="prompt">Prompt</label>
                    <textarea id="prompt" name="prompt" required
                        placeholder="A serene landscape with mountains at sunset, digital art, highly detailed">A serene landscape with mountains at sunset, digital art, highly detailed</textarea>
                </div>

                <div class="form-group">
                    <label for="negative_prompt">Negative Prompt</label>
                    <input type="text" id="negative_prompt" name="negative_prompt"
                        value="blurry, bad quality, worst quality, low resolution"
                        placeholder="Things to avoid...">
                </div>

                <div class="row-3">
                    <div class="form-group">
                        <label for="steps">Steps</label>
                        <input type="number" id="steps" name="steps" value="5" min="1" max="150">
                    </div>
                    <div class="form-group">
                        <label for="guidance">Guidance Scale</label>
                        <input type="number" id="guidance" name="guidance" value="7.5" min="1" max="30" step="0.5">
                    </div>
                    <div class="form-group">
                        <label for="seed">Seed (-1 = random)</label>
                        <input type="number" id="seed" name="seed" value="-1">
                    </div>
                </div>

                <div class="row">
                    <div class="form-group">
                        <label for="width">Width</label>
                        <select id="width" name="width">
                            <option value="256" selected>256</option>
                            <option value="384">384</option>
                            <option value="512">512</option>
                            <option value="640">640</option>
                            <option value="768">768</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label for="height">Height</label>
                        <select id="height" name="height">
                            <option value="256" selected>256</option>
                            <option value="384">384</option>
                            <option value="512">512</option>
                            <option value="640">640</option>
                            <option value="768">768</option>
                        </select>
                    </div>
                </div>

                <button type="submit" id="submitBtn">✨ Generate Image</button>
            </form>
        </div>

        <div class="card result-area">
            <div class="loading" id="loading">
                <div class="spinner"></div>
                <p>Generating your image... This may take a moment.</p>
            </div>
            <div class="error" id="error"></div>
            <div id="result"></div>
        </div>
    </div>

    <script>
        const form = document.getElementById('genForm');
        const loading = document.getElementById('loading');
        const errorDiv = document.getElementById('error');
        const resultDiv = document.getElementById('result');
        const submitBtn = document.getElementById('submitBtn');

        form.addEventListener('submit', async (e) => {
            e.preventDefault();

            submitBtn.disabled = true;
            loading.classList.add('active');
            errorDiv.classList.remove('active');
            resultDiv.innerHTML = '';

            const formData = new FormData(form);

            try {
                const response = await fetch('/generate', {
                    method: 'POST',
                    body: formData
                });

                if (!response.ok) {
                    const errData = await response.json();
                    throw new Error(errData.error || 'Generation failed');
                }

                const data = await response.json();
                resultDiv.innerHTML = `
                    <img src="data:image/png;base64,${data.image}" alt="Generated image">
                    <p class="meta">Prompt: "${data.prompt}" &bull; Seed: ${data.seed} &bull; ${data.time.toFixed(1)}s</p>
                `;
            } catch (err) {
                errorDiv.textContent = 'Error: ' + err.message;
                errorDiv.classList.add('active');
            } finally {
                loading.classList.remove('active');
                submitBtn.disabled = false;
            }
        });
    </script>
</body>
</html>
"""

#  Routes 

@app.route("/")
def index():
    return render_template_string(TEMPLATE)


@app.route("/generate", methods=["POST"])
def generate():
    try:
        prompt = request.form.get("prompt", "").strip()
        negative_prompt = request.form.get("negative_prompt", "").strip()
        num_steps = int(request.form.get("steps", 30))
        guidance_scale = float(request.form.get("guidance", 7.5))
        seed = int(request.form.get("seed", -1))
        width = int(request.form.get("width", 512))
        height = int(request.form.get("height", 512))

        if not prompt:
            return {"error": "Prompt is required"}, 400

        # Clamp values
        num_steps = max(1, min(num_steps, 150))
        guidance_scale = max(1.0, min(guidance_scale, 30.0))
        width = max(64, min(width, 1024))
        height = max(64, min(height, 1024))

        # Set seed
        generator = None
        if seed >= 0:
            generator = torch.Generator(device=DEVICE).manual_seed(seed)
        else:
            seed = torch.randint(0, 2**32, (1,)).item()
            generator = torch.Generator(device=DEVICE).manual_seed(seed)

        print(f"\n{'='*50}")
        print(f"Prompt: {prompt}")
        print(f"Negative: {negative_prompt or '(none)'}")
        print(f"Steps: {num_steps} | Guidance: {guidance_scale} | Seed: {seed}")
        print(f"Size: {width}x{height}")
        print(f"{'='*50}")

        start_time = time.time()

        # Generate image
        result = pipe(
            prompt=prompt,
            negative_prompt=negative_prompt if negative_prompt else None,
            num_inference_steps=num_steps,
            guidance_scale=guidance_scale,
            width=width,
            height=height,
            generator=generator,
        )

        elapsed = time.time() - start_time
        print(f"Generated in {elapsed:.1f}s")

        # Convert image to base64
        img = result.images[0]
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        img_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")

        return {
            "image": img_base64,
            "prompt": prompt,
            "seed": seed,
            "time": elapsed,
        }

    except Exception as e:
        print(f"Error: {e}")
        return {"error": str(e)}, 500


#  Run 

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
