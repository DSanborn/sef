// Attach to a project after reviewing its state bundle and issue-type names.
const entities = require('@jetbrains/youtrack-scripting-api/entities');
const workflow = require('@jetbrains/youtrack-scripting-api/workflow');

exports.rule = entities.Issue.onChange({
  title: 'Require a verification reference for review',
  guard: ctx => ctx.issue.fields.becomes(ctx.State, ctx.State.Review),
  action: ctx => {
    const evidence = ctx.issue.fields['SEF verification'];
    workflow.check(evidence && evidence.trim().length > 0,
      'Enter the verification receipt or scoped evidence URL before requesting review.');
  },
  requirements: {
    State: { type: entities.State.fieldType, Review: { name: 'Ready for Review' } },
    Verification: { type: entities.Field.stringType, name: 'SEF verification' }
  }
});
