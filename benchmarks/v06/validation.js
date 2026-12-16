function normalize(value) {
  if (typeof value === 'string') {
    const trimmed = value.replace(/^\s+|\s+$/g, '');
    if (trimmed.length >= 1 && trimmed.length <= 100) {
      return trimmed;
    }
  }
  return null;
}
