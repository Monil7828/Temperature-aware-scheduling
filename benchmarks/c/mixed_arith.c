int mixed_arith(int a, int b, int c, int d) {
  int x = (a + b) * (c - d);
  int y = (a - c) * (b + d);
  int z = x / (d + 1);
  return z + y;
}
