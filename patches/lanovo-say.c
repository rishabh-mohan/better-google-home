// lanovo-say MODEL TOKENS ESPEAK_DATA THREADS
// Speaks text sent to fd 3. A request is "ID TEXT\n"; the answer is frames of
// {uint32 id, uint32 bytes, 16 kHz mono int16 audio}, ended by one of no bytes.
// A frame with id 0 says the voice is loaded.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "c-api.h"

enum { conn = 3, rate = 16000 };

static void put(const void *data, size_t n) {
  const char *p = data;
  while (n > 0) {
    ssize_t w = write(conn, p, n);
    if (w <= 0) exit(0);
    p += w, n -= (size_t)w;
  }
}

static void frame(uint32_t id, const int16_t *pcm, uint32_t samples) {
  uint32_t head[2] = {id, samples * 2};
  put(head, sizeof head);
  if (samples) put(pcm, samples * 2);
}

int main(int argc, char **argv) {
  if (argc != 5) return fprintf(stderr, "lanovo-say MODEL TOKENS DATA THREADS\n"), 2;
  SherpaOnnxOfflineTtsConfig c;
  memset(&c, 0, sizeof c);
  c.model.vits.model = argv[1];
  c.model.vits.tokens = argv[2];
  c.model.vits.data_dir = argv[3];
  c.model.vits.noise_scale = 0.667f;
  c.model.vits.noise_scale_w = 0.8f;
  c.model.vits.length_scale = 1;
  c.model.num_threads = atoi(argv[4]);
  c.model.provider = "cpu";
  c.max_num_sentences = 1;
  c.silence_scale = 0.2f;
  const SherpaOnnxOfflineTts *tts = SherpaOnnxCreateOfflineTts(&c);
  if (!tts) return fprintf(stderr, "the voice did not load\n"), 1;
  int from = SherpaOnnxOfflineTtsSampleRate(tts);
  FILE *in = fdopen(dup(conn), "r");
  if (!in) return 1;
  frame(0, NULL, 0);

  char *line = NULL;
  size_t room = 0;
  while (getline(&line, &room, in) > 0) {
    char *text;
    uint32_t id = (uint32_t)strtoul(line, &text, 10);
    text[strcspn(text, "\r\n")] = 0;
    const SherpaOnnxGeneratedAudio *a = SherpaOnnxOfflineTtsGenerate(tts, text, 0, 1);
    if (a && a->n > 0) {
      float cut = 0.5f * (from < rate ? from : rate) * 0.99f;
      const SherpaOnnxLinearResampler *r = SherpaOnnxCreateLinearResampler(from, rate, cut, 6);
      const SherpaOnnxResampleOut *o = SherpaOnnxLinearResamplerResample(r, a->samples, a->n, 1);
      int16_t *pcm = malloc((size_t)o->n * 2 + 2);
      for (int i = 0; i < o->n; i++) {
        float v = o->samples[i] * 32767;
        pcm[i] = (int16_t)lrintf(v > 32767 ? 32767 : v < -32767 ? -32767 : v);
      }
      if (o->n > 0) frame(id, pcm, (uint32_t)o->n);
      free(pcm);
      SherpaOnnxLinearResamplerResampleFree(o);
      SherpaOnnxDestroyLinearResampler(r);
    }
    if (a) SherpaOnnxDestroyOfflineTtsGeneratedAudio(a);
    frame(id, NULL, 0);
  }
  return 0;
}
