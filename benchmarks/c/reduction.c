float reduce8(const float *values) {
  float sum = 0.0f;
  for (int i = 0; i < 8; ++i) {
    sum += values[i];
  }
  return sum;
}

