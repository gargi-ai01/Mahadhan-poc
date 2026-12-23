// Looks at a bill photo on the phone, before upload. It only advises: the farmer
// can always send the photo, and the server still checks every bill.
const PHOTO_CHECK_WIDTH = 900;
const DARK_BELOW = 70; // average brightness of the brighter half, 0-255
const SHARP_EDGE_BELOW = 24; // strength of the strongest 0.5% of edges, 0-1020

async function photoProblem(file) {
  if (!file.type.startsWith("image/") || !("createImageBitmap" in window)) return null;
  const bitmap = await createImageBitmap(file);
  const width = Math.min(PHOTO_CHECK_WIDTH, bitmap.width);
  const height = Math.round((bitmap.height * width) / bitmap.width);
  if (width < 3 || height < 3) return null;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d", { willReadFrequently: true });
  context.drawImage(bitmap, 0, 0, width, height);
  bitmap.close();
  return measurePhoto(context.getImageData(0, 0, width, height).data, width, height).problem;
}

function measurePhoto(pixels, width, height) {
  const grey = new Uint8Array(width * height);
  const brightness = new Uint32Array(256);
  for (let i = 0; i < grey.length; i += 1) {
    const p = i * 4;
    grey[i] = (pixels[p] * 299 + pixels[p + 1] * 587 + pixels[p + 2] * 114) / 1000;
    brightness[grey[i]] += 1;
  }

  // Paper is the bright part of the picture, so a dark table does not count against it.
  let left = grey.length / 2;
  let sum = 0;
  for (let level = 255; level >= 0 && left > 0; level -= 1) {
    const take = Math.min(left, brightness[level]);
    sum += take * level;
    left -= take;
  }
  const light = sum / (grey.length / 2);

  // Laplacian edges. Printed text covers little of a page, so judge the strongest few.
  const edges = new Uint32Array(1021);
  for (let y = 1; y < height - 1; y += 1) {
    for (let x = 1; x < width - 1; x += 1) {
      const i = y * width + x;
      edges[Math.abs(4 * grey[i] - grey[i - 1] - grey[i + 1] - grey[i - width] - grey[i + width])] += 1;
    }
  }
  let strongest = (width - 2) * (height - 2) * 0.005;
  let edge = 1020;
  while (edge > 0 && (strongest -= edges[edge]) > 0) edge -= 1;

  let problem = null;
  if (light < DARK_BELOW) problem = "dark";
  else if ((edge * 255) / Math.max(light, 1) < SHARP_EDGE_BELOW) problem = "blurry";
  return { light, edge, problem };
}
