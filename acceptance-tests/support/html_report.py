"""behave-html-formatter, completed: its totals miss every scenario under a Rule, and it gives no reason for a scenario
that ended in an error, such as a failed hook."""

from types import SimpleNamespace

from behave.model import Feature, Scenario
from behave_html_formatter import HTMLFormatter


class HTMLReport(HTMLFormatter):
    def scenario(self, scenario: Scenario) -> None:
        super().scenario(scenario)
        self.own_span = self.actual["act_step_embed_span"]

    def _check_last_scenario_status(self) -> None:
        scenario = self.last_scenario
        if scenario is None or not (scenario.status.is_failure() or scenario.status.is_error()):
            super()._check_last_scenario_status()
            return
        # An undefined step also ends its scenario in an error; the heading keeps saying which it is.
        if self.scenario_name.get("class") != "undefined":
            self.scenario_name.set("class", "failed")
            self.header.set("class", "failed")
        if scenario.error_message:
            # Not `embedding`: by now that may write under the next feature.
            self._doEmbed(self.own_span, "text/plain", scenario.error_message, "Scenario Error Message")

    def close(self) -> None:
        self.all_features = [_with_all_scenarios(f) for f in getattr(self, "all_features", [])]
        super().close()


def _with_all_scenarios(feature: Feature) -> SimpleNamespace:
    """What the base class reads of a feature for its totals; it takes `scenarios`, which holds none of a Rule's."""
    scenarios = [
        SimpleNamespace(status=s.status, steps=list(s.all_steps), duration=s.duration) for s in feature.walk_scenarios()
    ]
    return SimpleNamespace(status=feature.status, scenarios=scenarios, duration=sum(s.duration for s in scenarios))
