// Make plain Markdown tables sortable by clicking their headers.
// document$ emits on every page load, including instant navigation.
// Tablesort() without `new` builds the instance itself; it only binds events.
document$.subscribe(() => {
  const tables = document.querySelectorAll("article table:not([class])");
  tables.forEach((table) => Tablesort(table));
});
