import importlib.util
import pathlib
import unittest

spec = importlib.util.spec_from_file_location('validate_resume', pathlib.Path(__file__).with_name('validate-resume.py'))
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


class ValidateRunTest(unittest.TestCase):
    def setUp(self):
        self.sha = 'a' * 40
        self.run = {'event': 'push', 'path': validator.WORKFLOW,
                    'repository': {'full_name': 'owner/repo'},
                    'head_repository': {'full_name': 'owner/repo'}, 'head_sha': self.sha}

    def test_allowed_events(self):
        for event in ('push', 'workflow_dispatch'):
            self.run['event'] = event
            validator.validate_run(self.run, 'owner/repo', self.sha)

    def test_rejects_untrusted_runs(self):
        for field, value in [('event', 'pull_request'), ('event', 'schedule'),
                             ('path', 'other.yml'), ('repository', {'full_name': 'other/repo'}),
                             ('head_repository', {'full_name': 'fork/repo'}),
                             ('head_sha', 'b' * 40), ('head_sha', '')]:
            with self.subTest(field=field, value=value):
                run = dict(self.run, **{field: value})
                with self.assertRaises(ValueError):
                    validator.validate_run(run, 'owner/repo', self.sha)


class WorkflowSafetyTest(unittest.TestCase):
    def test_resume_id_passed_via_environment_in_both_stages(self):
        workflow = (pathlib.Path(__file__).parent.parent / 'workflows' / 'build-binary.yml').read_text()
        steps = workflow.split('- name: Verify resumed artifact source')[1:]
        self.assertEqual(len(steps), 2)
        for step in steps:
            step = step.split('\n      - ', 1)[0]
            self.assertIn('RESUME_RUN_ID: ${{ inputs.resume_run_id }}', step)
            self.assertIn('run: python3 .github/scripts/validate-resume.py "$RESUME_RUN_ID"', step)
            self.assertNotIn('${{ inputs.resume_run_id }}"', step)


if __name__ == '__main__':
    unittest.main()
