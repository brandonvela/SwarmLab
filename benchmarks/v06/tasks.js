function apply(input) {
  if (!input.tasks || !Array.isArray(input.tasks)) return input.tasks;
  if (input.action === 'create') {
    const normalizedTitle = normalize(input.title);
    if (normalizedTitle !== null) {
      const newTask = {
        id: input.id,
        title: normalizedTitle,
        done: false
      };
      return [...input.tasks, newTask];
    }
    return input.tasks;
  } else if (input.action === 'update') {
    return input.tasks.map(task => {
      if (task.id === input.id) {
        return { ...task, done: input.done };
      }
      return task;
    });
  } else if (input.action === 'delete') {
    return input.tasks.filter(task => task.id !== input.id);
  }
  return input.tasks;
}
