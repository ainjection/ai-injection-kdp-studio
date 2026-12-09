---
name: amazon-listing-pack
description: Generate a full Amazon/KDP product-listing image set on Higgsfield or Google Flow: hero on pure white, lifestyle in-use shot, feature infographic with callouts, and a macro detail close-up. Use for "amazon listing images", "product listing pack", "A+ content images", "amazon photos", or KDP/Amazon product visuals. Adapted from the Generative-Media-Skills recipe to run on Higgsfield/Flow.
---

# Amazon Listing Pack (Higgsfield / Google Flow)

4 listing images in parallel. Engine: Higgsfield `generate_image` (nano_banana_pro for product/
lifestyle/detail, gpt_image_2 for the infographic since it renders TEXT). All 1:1, ~2000px.

## Inputs
- `product_name` (required) - e.g. "Stainless Steel Water Bottle 32oz".
- `product_category` (required) - e.g. "Kitchen & Dining".
- `key_features` (required) - comma-separated, e.g. "leak-proof lid, BPA-free, keeps cold 24h".
- `target_buyer` (optional, default general consumer).
- `product_image` (optional) - base reference; if given, pass as `medias:[{role:"image"}]` to keep the real product.

## The 4 images (generate together)
1. **Hero (white bg)** - `nano_banana_pro`, 1:1: "Professional Amazon main listing hero of
   {{product}}. Pure white #FFFFFF background, product centered, soft studio lighting, no shadows,
   ultra sharp, commercial product photography, 2000x2000 quality."
2. **Lifestyle / in-use** - `nano_banana_pro`, 1:1: "{{product}} being used by {{target_buyer}} in
   a natural {{category}} setting. Warm natural light, aspirational but relatable, slight bokeh.
   Commercial lifestyle photography."
3. **Feature infographic** - `gpt_image_2` (high, renders clean text), 1:1: "Amazon A+ product
   infographic for {{product}} with 4-5 callout arrows labelling these features: {{key_features}}.
   Clean light background, bold professional typography + icons, benefit layout." (gpt_image_2 = clean English text, no gibberish.)
4. **Macro detail** - `nano_banana_pro`, 1:1: "Extreme macro detail of {{product}}: premium
   materials, texture, craftsmanship. Studio lighting, white bg, ultra-sharp, shows quality."

Present in order: hero -> lifestyle -> infographic -> detail.

## Rules
- Before any paid generation, send the user the prompt and the cost and wait for an explicit go.
- Preflight cost (get_cost:true). nano_banana_pro ignores `quality`; for the infographic set gpt_image_2 quality:"high".
- Keep a record of all 4 images with their exact prompts, so a winning look can be repeated.
- Pairs with a KDP book pipeline (coloring or text books) for Amazon book listings.
