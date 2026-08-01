import numpy as np
import pandas as pd
from market_risk_engine.attribution import parametric_component_var
from market_risk_engine.limits import evaluate_limits
from market_risk_engine.stress import hypothetical_stress


def mini_config():
    return {"positions":[{"instrument":"A","asset_class":"Equity"},{"instrument":"B","asset_class":"FX"}], "stress_scenarios":{"shock":{"Equity":-.1,"B":.2}}, "limits":{"portfolio_var_99":.01,"expected_shortfall_975":.02,"stress_loss":.05,"concentration":.8,"asset_class_exposure":.8,"fx_exposure":.8}}


def test_stress_scenario_signs_and_aggregation():
    values = pd.Series({"A":1000.0,"B":-500.0})
    returns = pd.DataFrame({"A":[.01,-.01],"B":[.02,-.02]})
    result = hypothetical_stress(mini_config(), values, returns)
    assert result.set_index("instrument").loss.to_dict() == {"A":100.0,"B":100.0}
    assert result.loss.sum() == 200.0


def test_parallel_rate_shock_uses_duration_and_basis_points():
    cfg = {"positions":[{"instrument":"BOND","asset_class":"Fixed Income","duration":8.0},{"instrument":"EQ","asset_class":"Equity"}],"stress_scenarios":{"rates":{"parallel_rate_bp":100}}}
    values = pd.Series({"BOND":1000.0,"EQ":500.0})
    returns = pd.DataFrame({"BOND":[.01,-.01],"EQ":[.02,-.02]})
    result = hypothetical_stress(cfg, values, returns).set_index("instrument")
    assert np.isclose(result.loc["BOND","loss"],80.0)
    assert result.loc["EQ","loss"] == 0.0


def test_component_var_reconciles_euler_identity():
    rng = np.random.default_rng(3)
    returns = pd.DataFrame(rng.normal(0,.01,(1000,2)), columns=["A","B"])
    attr = parametric_component_var(returns, pd.Series({"A":1000.0,"B":500.0}), .99)
    assert abs(attr.attrs["reconciliation_error"]) < 1e-10
    assert np.isclose(attr.component_var.sum(), attr.attrs["portfolio_var_zero_mean"])


def test_limits_flag_breach():
    cfg = mini_config(); values = pd.Series({"A":1000.0,"B":500.0})
    metrics = pd.DataFrame([{"method":"historical","confidence":.99,"var":30,"expected_shortfall":40},{"method":"historical","confidence":.975,"var":25,"expected_shortfall":40}])
    stress = pd.DataFrame([{"scenario":"x","loss":100.0}])
    attr = pd.DataFrame({"component_var":[20.0,5.0]})
    limits = evaluate_limits(pd.Timestamp("2024-01-01"), cfg, values, metrics, stress, attr)
    assert (limits.status == "BREACH").any()
    assert set(limits.columns) == {"date","metric","value","limit_value","status"}
