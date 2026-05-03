int thermal_guardband(int a, int b, int c, int d, int e) {
  int hot0 = a / (b + 1);
  int hot1 = c / (d + 1);
  int hot2 = e / (a + 1);
  int hot3 = b / (c + 1);

  int cool0 = a + b;
  int cool1 = c + d;
  int cool2 = d + e;
  int cool3 = a + e;

  int mix0 = hot0 * cool0;
  int mix1 = hot1 * cool1;
  int mix2 = hot2 * cool2;
  int mix3 = hot3 * cool3;

  return (mix0 + mix1) + (mix2 + mix3);
}
