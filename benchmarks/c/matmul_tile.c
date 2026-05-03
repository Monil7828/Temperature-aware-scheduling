void matmul_tile(const float *a, const float *b0, const float *b1, float *out) {
  float acc0 = 0.0f;
  float acc1 = 0.0f;
  for (int k = 0; k < 4; ++k) {
    float av = a[k];
    acc0 += av * b0[k];
    acc1 += av * b1[k];
  }
  out[0] = acc0 + acc1;
}

