function apply(input) {
  const { tasks, action, id, title, done } = input;
  if (!tasks || !Array.isArray(tasks)) return tasks;

  switch (action) {
    case 'create':
      if (title && normalize(title) !== null) {
        const newTask = {
          id: tasks.length > 0 ? tasks[tasks.length - 1].id + 1 : 1,
          title: normalize(title),
          done: false
        };
        tasks.push(newTask);
      }
      break;
    case 'update':
      if (id !== undefined) {
        const task = tasks.find(t => t.id === id);
        if (task) {
          task.done = done;
        }
      }
      break;
    case 'delete':
      if (id !== undefined) {
        const index = tasks.findIndex(t => t.id === id);
        if (index !== -1) {
          tasks.splice(index, 1);
        }
      }
      break;
    default:
      break;
  }

  return tasks;
}
