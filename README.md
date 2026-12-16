# GIF Control

A Quarto extension for revealjs presentations. It lets you choose, for each GIF, whether it loops as usual or plays once (or a set number of times) and then stays on its last frame. The GIF files themselves are never changed.

I wanted this for teaching slides. A reaction GIF that loops forever pulls attention away from whatever you're saying next, but editing the files means keeping two copies of each one.

## Installing

```bash
quarto add bergam0t/quarto-gif-control
```

This installs the extension under the `_extensions` subdirectory. If you're using version control, check this directory in.

Then add the plugin to your document or `_quarto.yml`:

```yaml
revealjs-plugins:
  - gif-control
```

## Using

Add a class or attribute to the image:

```markdown
![](reaction.gif){.play-once}       <!-- play once, then hold the last frame -->
![](demo.gif){gif-plays=3}          <!-- play three times, then hold -->
![](spinner.gif){gif-plays=loop}    <!-- loop forever, the GIF as it is -->
```

GIFs with neither loop as usual, unless you change the default (see [Options](#options)).

The class or attribute can also go on anything that contains the image, such as a slide or a div, to apply it to every GIF inside. The closest one wins, so a `{gif-plays=loop}` image on a `{.play-once}` slide still loops.

```markdown
## Reactions {.play-once}
```

A GIF that plays a set number of times starts again from its first frame:

- when its slide is shown, including when you come back to it;
- when the fragment that contains it is shown, so it doesn't finish before anyone sees it;
- when you click it.

## Options

Set options in the document YAML:

```yaml
gif-control:
  plays: loop
  replay-on-click: true
```

| Option            | Default | Effect                                                                               |
|-------------------|---------|--------------------------------------------------------------------------------------|
| `plays`           | `loop`  | How many times a GIF with no class or attribute plays: `loop`, or a number such as `1`. |
| `replay-on-click` | `true`  | Clicking a GIF that this extension controls plays it again. The pointer changes over it to show this. |

## How it works

A GIF loops because of one small block in the file, the NETSCAPE2.0 application extension. Without that block, browsers play the animation once and stop on the last frame. With it, they play the GIF one more time than the loop count it holds, or forever if the count is 0.

For each GIF that shouldn't loop forever, the plugin fetches the file and copies its bytes, leaving the block out (one play) or writing it with a loop count of one less than the number of plays. It reads only the file's block structure and doesn't decode any image data, so this is quick even for large GIFs. The browser does all the decoding and drawing as usual.

The copy is shown from a `blob:` URL. Giving the image a new `blob:` URL makes the browser start the animation again from the first frame, which is how the plugin restarts it. Until a GIF is first shown, the image keeps its original file.

## Limitations

- The GIF has to be fetched by the page, so the deck must be served over HTTP (for example with `quarto preview`, or on GitHub Pages). Opened straight from a file (`file://`), the browser blocks the fetch, and GIFs keep looping. The same happens for a GIF on another site that doesn't allow cross-origin requests. Each of these logs a warning in the browser console.
- Only images whose address ends in `.gif` (or `data:image/gif` URLs, as used by `embed-resources: true`) are affected.
- The tests run only in Chromium. Playing once (no loop block) should work the same in every browser, but `gif-plays` above 1 relies on how the browser counts loops, which hasn't been checked in Firefox or Safari.

## Developing

The tests render decks with Quarto and check them in Chromium with Playwright, by taking screenshots of a test GIF that switches between a red and a blue frame:

```bash
pip install -r tests/requirements.txt
playwright install chromium
pytest tests
```

The example deck uses the `sammi-brand` format and the `show-code` filter, which aren't part of this extension. To render it, install them first:

```bash
quarto add bergam0t/quarto-sammi-brand
quarto add bergam0t/quarto-show-code
quarto render example.qmd
```

## Generative AI use disclosure and policy

This extension has been written by Claude (Opus 5.5).

Unlike my core repositories, where all AI-generated code is reviewed, this is just a small helper for slide generation. I have not reviewed all AI-generated code in this instance, but have tested the resulting extension in my own projects.

We are happy to accept AI-supported contributions to this extension, but reserve the right to reject pull requests which are not felt to add value to the project.

### A note about AI usage from Sammi

I've been coding for over ten years, love the act of coding, and have significant concerns about the ethics and environmental impact of AI. However, I can't deny its utility as a solo maintainer when it comes to making all the features I want to include in my projects a reality. I hope you find these projects useful enough to help offset some of the downsides of AI, and will use them to help do some good in the world, or at least use them to claw back some of your time so you can spend more of it enjoying being human. For my part, I will continue to use AI critically and carefully, and I will try to make environmentally-conscious choices in my personal life to help balance the scales.
