// Play the demo: a terminal and a script type themselves, then the window they
// open changes with each click.
//
// The page already contains the whole text and pictures. Characters not typed
// yet are painted transparent with the CSS Custom Highlight API, so the DOM,
// the copy button and assistive technologies always see the complete text.
// Everything on screen is a function of the elapsed time, which is what lets
// the reader scrub, jump to a step or move by result with the arrow keys.
// Browsers without that API, and visitors who prefer reduced motion, get the
// static version: the complete text and the last picture.
//
// Steps, their duration and the time between two pictures come from the JSON
// embedded in the page by .scripts/dev/generate_docs_widgets.py.

// Longest step between two frames: a tab left in the background must resume
// where it was, not jump to the end.
const DEMO_MAX_FRAME = 100;

// Text of an element, hidden from a given character to its end.
function createTypedText(element, pending) {
  const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  const nodes = [];
  let length = 0;
  while (walker.nextNode()) {
    nodes.push({ node: walker.currentNode, start: length });
    length += walker.currentNode.length;
  }
  const hidden = new Range();
  hidden.selectNodeContents(element);
  // Show a share of the text, from 0 to 1.
  return (share) => {
    const shown = Math.floor(share * length);
    if (shown >= length) {
      pending.delete(hidden);
      return;
    }
    const { node, start } = nodes.findLast((entry) => entry.start <= shown);
    hidden.setStart(node, shown - start);
    pending.add(hidden);
  };
}

// Add to each step the texts it types, its output and its pictures.
function demoSchedule(demo, steps, pending) {
  return steps.map((step, index) => {
    const typed = demo.querySelector(
      `[data-typed="${index}"], [data-code="${index}"] code`,
    );
    const output = demo.querySelector(`[data-output="${index}"]`);
    return {
      ...step,
      typed,
      output,
      type: typed && createTypedText(typed, pending),
      print: output && createTypedText(output, pending),
      pictures: [...demo.querySelectorAll(`[data-step="${index}"]`)],
    };
  });
}

function createDemoControls(duration, steps) {
  const controls = document.createElement("div");
  controls.className = "ez-demo__controls";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "md-button";
  const progress = document.createElement("input");
  progress.type = "range";
  progress.max = duration;
  progress.setAttribute("aria-label", "Demo progress");
  const chapters = document.createElement("div");
  chapters.className = "ez-demo__chapters";
  const chapterButtons = steps.map(({ label, start, end }) => {
    const chapter = document.createElement("button");
    chapter.type = "button";
    chapter.textContent = label;
    // Space the chapters like the steps on the slider above them.
    chapter.style.flexGrow = end - start;
    return chapter;
  });
  chapters.append(...chapterButtons);
  controls.append(button, progress, chapters);
  return { controls, button, progress, chapterButtons };
}

function mountStartupDemo(demo, pending, signal) {
  const { pictureMs, steps } = JSON.parse(demo.querySelector("script").textContent);
  const schedule = demoSchedule(demo, steps, pending);
  const duration = schedule.at(-1).end;
  const pictures = schedule.flatMap((step) => step.pictures);
  const terminal = demo.querySelector(".ez-terminal pre");

  const { controls, button, progress, chapterButtons } =
    createDemoControls(duration, schedule);
  demo.append(controls);

  let elapsed = duration;
  let previous = null;
  let frame = 0;
  let printed = null;

  function render() {
    const current = schedule.find((step) => elapsed < step.end);
    for (const step of schedule) {
      const running = step === current;
      step.type?.(Math.min(Math.max(elapsed - step.start, 0) / (step.at - step.start), 1));
      step.print?.(elapsed >= step.at ? 1 : 0);
      if (step.typed?.dataset.typed) step.typed.toggleAttribute("data-running", running);
    }
    // The terminal follows its last output, then lets the reader scroll.
    const output = schedule.findLast((step) => step.output && elapsed >= step.start);
    if (output !== printed) {
      printed = output;
      terminal.scrollTop = output ? output.typed.offsetTop - terminal.offsetTop : 0;
    }
    // The picture on screen belongs to the last step that produced one.
    const shown = schedule.findLast(
      (step) => step.pictures.length && elapsed >= step.at,
    );
    const position = shown && Math.floor((elapsed - shown.at) / pictureMs);
    const visible = shown?.pictures[position] ?? shown?.pictures.at(-1);
    for (const picture of pictures) {
      picture.hidden = false;
      picture.classList.toggle("ez-frame--pending", picture !== visible);
    }
    const step = current ? schedule.indexOf(current) : schedule.length - 1;
    chapterButtons.forEach((chapter, index) =>
      chapter.toggleAttribute("aria-current", index === step),
    );
    progress.value = elapsed;
    progress.setAttribute(
      "aria-valuetext",
      `Step ${step + 1} of ${schedule.length}: ${schedule[step].label}`,
    );
    const label = elapsed >= duration ? "Replay" : "Play";
    button.textContent = frame ? "Pause" : label;
  }

  function pause() {
    cancelAnimationFrame(frame);
    frame = 0;
    render();
  }

  function tick(now) {
    // Frame timestamps can predate play(), so time runs from the first frame.
    const delta = Math.min(now - (previous ?? now), DEMO_MAX_FRAME);
    elapsed = Math.min(elapsed + delta, duration);
    previous = now;
    frame = elapsed < duration ? requestAnimationFrame(tick) : 0;
    render();
  }

  function play() {
    cancelAnimationFrame(frame);
    if (elapsed >= duration) elapsed = 0;
    previous = null;
    frame = requestAnimationFrame(tick);
    render();
  }

  button.addEventListener("click", () => (frame ? pause() : play()), { signal });
  progress.addEventListener("input", () => {
    elapsed = Number(progress.value);
    pause();
  }, { signal });
  // An arrow key moves by one result: a millisecond would not be noticeable.
  progress.addEventListener("keydown", (event) => {
    const forward = ["ArrowRight", "ArrowUp"].includes(event.key);
    if (!forward && !["ArrowLeft", "ArrowDown"].includes(event.key)) return;
    event.preventDefault();
    elapsed = forward
      ? schedule.find(({ at }) => at > elapsed)?.at ?? duration
      : schedule.findLast(({ at }) => at < elapsed)?.at ?? 0;
    pause();
  }, { signal });
  chapterButtons.forEach((chapter, index) =>
    chapter.addEventListener("click", () => {
      elapsed = schedule[index].start;
      play();
    }, { signal }),
  );

  // Start once, when the reader reaches the demo.
  const observer = new IntersectionObserver((entries) => {
    if (entries.some((entry) => entry.isIntersecting)) {
      observer.disconnect();
      if (!frame && elapsed >= duration) play();
    }
  }, { threshold: 0.2 });
  observer.observe(demo);
  render();

  signal.addEventListener("abort", () => {
    observer.disconnect();
    elapsed = duration;
    pause();
    pictures.forEach((picture, index) => {
      picture.hidden = index < pictures.length - 1;
      picture.classList.remove("ez-frame--pending");
    });
    controls.remove();
  });
}

// document$ emits on every page load, including instant navigation. Each
// emission stops the demo of the page being left before mounting the new one.
let demoLifetime = new AbortController();

function mountStartupDemos() {
  demoLifetime.abort();
  demoLifetime = new AbortController();
  const demos = document.querySelectorAll(".ez-demo");
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  if (!demos.length || still.matches || !("highlights" in CSS)) return;

  const pending = new Highlight();
  CSS.highlights.set("ez-demo-pending", pending);
  const { signal } = demoLifetime;
  demos.forEach((demo) => mountStartupDemo(demo, pending, signal));
  still.addEventListener("change", () => demoLifetime.abort(), { signal });
}

document$.subscribe(mountStartupDemos);
