static void swap_if_needed(int *a, int *b) {
  if (*a > *b) {
    int tmp = *a;
    *a = *b;
    *b = tmp;
  }
}

void sort8(int *v) {
  swap_if_needed(&v[0], &v[1]);
  swap_if_needed(&v[2], &v[3]);
  swap_if_needed(&v[4], &v[5]);
  swap_if_needed(&v[6], &v[7]);

  swap_if_needed(&v[0], &v[2]);
  swap_if_needed(&v[1], &v[3]);
  swap_if_needed(&v[4], &v[6]);
  swap_if_needed(&v[5], &v[7]);

  swap_if_needed(&v[1], &v[2]);
  swap_if_needed(&v[5], &v[6]);
  swap_if_needed(&v[0], &v[4]);
  swap_if_needed(&v[3], &v[7]);

  swap_if_needed(&v[1], &v[5]);
  swap_if_needed(&v[2], &v[6]);
  swap_if_needed(&v[1], &v[4]);
  swap_if_needed(&v[3], &v[6]);
  swap_if_needed(&v[2], &v[4]);
  swap_if_needed(&v[3], &v[5]);
  swap_if_needed(&v[3], &v[4]);
}

