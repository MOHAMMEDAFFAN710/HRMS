test('uses React Router and the Careline build scripts', () => {
  const packageJson = require('../package.json');
  expect(packageJson.dependencies['react-router-dom']).toBeDefined();
  expect(packageJson.scripts.build).toContain('react-scripts build');
});
