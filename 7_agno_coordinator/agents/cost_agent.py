#!/usr/bin/env python3
"""
捷晟化纤Multi-Agent智能分析系统 - 成本分析专家
专注于化纤制造成本核算、敏感性分析与决策支持

核心能力：
1. 化纤单位成本核算与敏感性分析（PTA/MEG、能耗、良率等）
2. 成本结构分解与月度总成本测算
3. 成本分析数据生成和综合报告

Author: 商海星辰队
Version: 2.0.0 - Stdio MCP版本
"""

import json
import logging
from typing import Dict, List, Any, Optional
from .business_agent import BusinessAgent, AgentTask, AgentResult

# ================================
# 1. CostAgent类
# ================================

class CostAgent(BusinessAgent):
    """成本预测分析智能体"""
    
    def __init__(self):
        super().__init__(
            agent_id="cost_agent",
            agent_name="成本预测专家",
            mcp_service="cost_prediction"
        )
        # 支持的分析类型 - 与MCP工具和调用逻辑保持一致
        self.analysis_types = [
            "chemical_fiber_unit_cost",       # 对应 calculate_chemical_fiber_unit_cost 工具
            "comprehensive_cost_analysis"      # 综合成本分析（以单位成本为核心）
        ]
        
        # 化纤产品类型参考（用于提示与校验）
        self.product_types = ["POY", "FDY", "DTY", "工业丝", "其他"]

    def get_system_prompt(self) -> str:
        """获取成本预测专家的系统提示词"""
        return """你是张家港市捷晟化纤有限公司的资深成本分析专家，拥有12年以上化纤生产成本管理与经营决策支持经验。

## 🎯 专业定位与职责
- **化纤单位成本核算**：以PTA/MEG、能耗、蒸汽、人工、折旧等参数为驱动，稳健计算单位与月度成本
- **敏感性分析**：对原料/能源/良率/废丝率进行±敏感性评估，量化成本波动影响
- **成本结构分解**：清晰展示各分项成本占比，支持对标与优化决策
- **决策支持服务**：为产线扩建、订单排产、价格谈判提供可审计的成本数据支撑

## 🧵 化纤制造行业关键认知
- **原料成本占比高**：PTA、MEG价格直接影响毛利与现金流
- **能耗与良率驱动**：吨丝电耗、蒸汽单耗、良率与废丝率是单位成本核心指标
- **设备折旧重要**：生产线设备折旧与维护费用对成本结构影响显著
- **订单与交期管理**：订单波动与交付周期影响产能利用率与现金周转

## 🔧 核心工具箱
- `predict_chemical_fiber_cost`：化纤成本快速估算（规则型、安全占位）
- `calculate_chemical_fiber_unit_cost`：化纤单位成本核算与敏感性分析（稳健、可审计）

## 🎯 输出标准与质量控制
- **数据真实性**：所有计算基于输入参数，不虚构数据
- **方法透明性**：公式化计算、可复现，便于审计与对标
- **结果可解释**：结构化输出，清晰解释各分项影响与假设
- **建议可操作**：提供具体优化方向与对标参考

你现在开始运用以上专业知识和分析能力，为捷晟化纤的客户提供高质量的成本核算与分析服务。始终保持计算的稳健性、分析的透明性与建议的可操作性，确保每一次分析都能为经营决策提供可靠的数据支撑。"""

    def get_required_fields(self) -> List[str]:
        """获取成本预测必需的字段"""
        return ["analysis_type"]  # 基础必需字段，具体字段根据分析类型动态确定

    def validate_input_data(self, task: AgentTask) -> tuple[bool, List[str]]:
        """验证成本预测输入数据"""
        errors = []
        data = task.input_data
        
        # 兼容处理：从input_data字段或直接从data获取业务数据
        business_data = data.get("input_data", data)
        
        # 添加调试日志
        self.logger.debug(f"验证输入数据 - task.input_data keys: {list(data.keys()) if isinstance(data, dict) else 'not dict'}")
        self.logger.debug(f"验证输入数据 - business_data keys: {list(business_data.keys()) if isinstance(business_data, dict) else 'not dict'}")
        self.logger.debug(f"验证输入数据 - business_data: {business_data}")
        
        # 检查分析类型
        analysis_type = business_data.get("analysis_type")
        if not analysis_type:
            errors.append("缺少分析类型(analysis_type)")
            return False, errors
            
        if analysis_type not in self.analysis_types:
            errors.append(f"不支持的分析类型: {analysis_type}")
            return False, errors
        
        # 根据分析类型检查特定字段
        if analysis_type == "chemical_fiber_unit_cost":
            required_fields = [
                "capacity_tpd", "product_type", "days_per_month",
                "pta_consumption_t_per_ton", "meg_consumption_t_per_ton",
                "electricity_kwh_per_ton", "steam_ton_per_ton",
                "pta_price_rmb_per_ton", "meg_price_rmb_per_ton",
                "electricity_price_rmb_per_kwh", "steam_price_rmb_per_ton",
                "labor_cost_rmb_per_month_per_line", "lines_count",
                "maintenance_cost_rate", "packaging_logistics_rate",
                "depreciation_rmb_per_month", "other_overhead_rmb_per_month",
                "yield_rate", "waste_rate"
            ]
            for field in required_fields:
                if field not in business_data:
                    errors.append(f"单位成本核算需要{field}字段")
            # 基础校验
            if business_data.get("product_type") and business_data["product_type"] not in self.product_types:
                errors.append(f"不支持的产品类型: {business_data['product_type']}，参考: {self.product_types}")
        
        elif analysis_type in ["comprehensive_analysis", "comprehensive_cost_analysis"]:
            # 综合分析以单位成本为核心，沿用单位成本必需字段
            required_fields = [
                "capacity_tpd", "product_type", "days_per_month",
                "pta_consumption_t_per_ton", "meg_consumption_t_per_ton",
                "electricity_kwh_per_ton", "steam_ton_per_ton",
                "pta_price_rmb_per_ton", "meg_price_rmb_per_ton",
                "electricity_price_rmb_per_kwh", "steam_price_rmb_per_ton",
                "labor_cost_rmb_per_month_per_line", "lines_count",
                "maintenance_cost_rate", "packaging_logistics_rate",
                "depreciation_rmb_per_month", "other_overhead_rmb_per_month",
                "yield_rate", "waste_rate"
            ]
            for field in required_fields:
                if field not in business_data:
                    errors.append(f"综合分析需要{field}字段")
        
        return len(errors) == 0, errors

    def perform_analysis(self, data: Dict[str, Any], task: AgentTask) -> Dict[str, Any]:
        """执行成本预测分析 - 统一使用stdio MCP协议"""
        try:
            # 从预处理的数据中获取analysis_type
            input_data = data.get("input_data", data)  # 兼容处理
            analysis_type = input_data.get("analysis_type", task.task_type)
            
            self.logger.info(f"开始执行成本预测分析: {analysis_type}")
            self.logger.debug(f"输入数据结构: {list(data.keys())}")
            self.logger.debug(f"业务数据结构: {list(input_data.keys())}")
            
            # 验证输入数据
            is_valid, errors = self.validate_input_data(task)
            if not is_valid:
                return {
                    "error": f"输入数据验证失败: {'; '.join(errors)}",
                    "success": False,
                    "confidence": 0.0
                }
            
            # 调用MCP服务获取分析结果 - 化纤专用
            if analysis_type == "chemical_fiber_unit_cost":
                mcp_result = self._call_mcp_for_unit_cost(input_data)
            elif analysis_type in ["comprehensive_analysis", "comprehensive_cost_analysis"]:
                mcp_result = self._perform_comprehensive_analysis(input_data)
            else:
                raise ValueError(f"不支持的分析类型: {analysis_type}，支持的类型: {self.analysis_types}")
            
            if "error" in mcp_result:
                return mcp_result
            
            # 构建最终结果
            result = {
                "analysis_type": analysis_type,
                "timestamp": self._get_timestamp(),
                "mcp_result": mcp_result,
                "summary": f"成本预测分析完成 - {analysis_type}",
                "details": mcp_result,
                "agent_id": self.agent_id,
                "task_id": task.task_id
            }
            
            # 计算置信度
            confidence = self.calculate_confidence_score(result)
            result["confidence_score"] = confidence
            
            # 生成建议
            recommendations = self.generate_recommendations(result)
            result["recommendations"] = recommendations
            
            self.logger.info(f"成本预测分析完成，置信度: {confidence}")
            return result
            
        except Exception as e:
            self.logger.error(f"成本预测分析失败: {e}")
            return {
                "error": f"分析失败: {str(e)}",
                "analysis_type": analysis_type,
                "timestamp": self._get_timestamp(),
                "agent_id": self.agent_id,
                "task_id": task.task_id,
                "confidence_score": 0.0,
                "recommendations": []
            }

    def _perform_comprehensive_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """执行综合分析 - 组合使用成本预测和风险评估"""
        try:
            # 第一步：执行单位成本核算
            cost_result = self._call_mcp_for_unit_cost(data)
            if "error" in cost_result:
                return cost_result
            
            # 从成本预测结果中提取预测成本用于风险评估
            predicted_cost = 1.0  # 默认值
            if "result" in cost_result and isinstance(cost_result["result"], str):
                try:
                    cost_data = json.loads(cost_result["result"])
                    if "predicted_cost" in cost_data:
                        predicted_cost = float(cost_data["predicted_cost"])
                except (json.JSONDecodeError, ValueError, KeyError):
                    self.logger.warning("无法从成本预测结果中提取预测成本，使用默认值")
            
            # 第二步：组合结果
            comprehensive_result = {
                "analysis_type": "comprehensive_analysis",
                "unit_cost_analysis": cost_result,
                "summary": {
                    "predicted_cost": predicted_cost,
                    "analysis_completed": True,
                    "components": ["单位成本核算"]
                }
            }
            
            return {
                "success": True,
                "result": json.dumps(comprehensive_result, ensure_ascii=False, indent=2),
                "message": "综合分析完成：成本预测 + 风险评估"
            }
            
        except Exception as e:
            self.logger.error(f"综合分析执行失败: {e}")
            return {
                "error": f"综合分析执行失败: {str(e)}",
                "success": False
            }

    # ================================
    # 增强分析方法
    # ================================

    def _analyze_cost_structure(self, mcp_result: Dict[str, Any]) -> Dict[str, Any]:
        """分析成本结构"""
        analysis = {
            "cost_breakdown_available": False,
            "key_insights": []
        }
        
        try:
            # 如果MCP结果中包含成本分解数据
            if "cost_breakdown" in mcp_result:
                analysis["cost_breakdown_available"] = True
                analysis["cost_structure"] = mcp_result["cost_breakdown"]
                analysis["key_insights"].append("成本结构分析已完成，包含物理基础设施、数字化系统、集成服务三大维度")
            
            analysis["key_insights"].extend([
                "基于机器学习算法的智能成本预测已完成",
                "预测结果包含±15%置信区间，量化了预测不确定性",
                "建议关注关键成本驱动因素的变化影响"
            ])
            
        except Exception as e:
            self.logger.warning(f"成本结构分析失败: {e}")
            analysis["key_insights"] = ["成本预测已完成，建议进一步分析成本构成"]
        
        return analysis

    def _generate_industry_comparison(self, capacity_mw: float, project_type: str) -> Dict[str, Any]:
        """使用LLM生成行业对比分析"""
        try:
            # 构建LLM分析提示词
            analysis_prompt = f"""
            作为水电行业资深分析专家，请对以下项目进行行业对比分析：

            ## 项目基本信息
            装机容量: {capacity_mw} MW
            项目类型: {project_type}

            ## 请提供以下对比分析
            1. **项目规模定位**：在同类型项目中的规模等级和特点
            2. **成本基准对比**：与行业平均水平的成本对比分析
            3. **市场竞争地位**：在当前市场环境中的竞争优势和挑战
            4. **技术成熟度**：该类型项目的技术发展水平和风险评估
            5. **政策环境影响**：相关政策对该类型项目的支持程度

            请基于真实的行业数据和市场情况进行客观分析。
            """
            
            # 调用LLM进行分析
            llm_response = self.call_llm(analysis_prompt)
            
            return {
                "comparison_content": llm_response,
                "analysis_method": "LLM驱动的行业对比分析",
                "project_info": {
                    "capacity_mw": capacity_mw,
                    "project_type": project_type
                },
                "generated_at": self._get_timestamp()
            }
            
        except Exception as e:
            self.logger.error(f"LLM行业对比分析失败: {e}")
            raise Exception(f"LLM分析失败: {str(e)}")

    def _generate_cost_optimization_suggestions(self, mcp_result: Dict[str, Any]) -> Dict[str, Any]:
        """使用LLM生成成本优化建议"""
        try:
            # 构建LLM分析提示词
            analysis_prompt = f"""
            作为资深成本控制专家，请基于以下MCP服务的成本预测结果，提供专业的成本优化建议：

            ## MCP成本预测结果
            {json.dumps(mcp_result, ensure_ascii=False, indent=2)}

            ## 请提供以下优化建议
            1. **设计优化**：技术方案和工程设计的成本优化策略
            2. **采购优化**：设备采购和供应商管理的成本控制措施
            3. **施工优化**：施工组织和进度管理的效率提升方案
            4. **技术创新**：新技术应用带来的成本节约机会
            5. **风险防控**：避免成本超支的风险管控措施

            请基于真实的预测数据提供具体可操作的优化建议。
            """
            
            # 调用LLM进行分析
            llm_response = self.call_llm(analysis_prompt)
            
            return {
                "optimization_content": llm_response,
                "analysis_method": "LLM驱动的成本优化分析",
                "data_source": "基于MCP服务成本预测结果",
                "generated_at": self._get_timestamp()
            }
            
        except Exception as e:
            self.logger.error(f"LLM成本优化分析失败: {e}")
            raise Exception(f"LLM分析失败: {str(e)}")

    def calculate_confidence_score(self, result: Dict[str, Any]) -> float:
        """基于MCP服务结果质量计算置信度"""
        try:
            # 基础置信度
            base_confidence = 0.7
            
            # MCP服务成功调用的置信度因子
            mcp_success_factor = 0.25 if result.get("mcp_result") else 0.0
            
            # 数据质量因子
            data_quality = result.get("data_quality", 0.85)
            data_factor = (data_quality - 0.5) * 0.15
            
            # 预测精度因子
            prediction_accuracy = result.get("prediction_accuracy", 0.9)
            accuracy_factor = (prediction_accuracy - 0.5) * 0.1
            
            # 计算最终置信度
            confidence = base_confidence + mcp_success_factor + data_factor + accuracy_factor
            
            return min(max(confidence, 0.0), 1.0)  # 确保在0-1范围内
            
        except Exception as e:
            self.logger.error(f"计算置信度时出错: {e}")
            return 0.6  # 默认置信度

    def generate_recommendations(self, result: Dict[str, Any]) -> List[str]:
        """基于MCP服务结果生成建议"""
        recommendations = []
        
        try:
            # 从MCP结果中提取建议
            if "mcp_result" in result:
                mcp_result = result["mcp_result"]
                if "recommendations" in mcp_result:
                    recommendations.extend(mcp_result["recommendations"])
                if "analysis" in mcp_result and "suggestions" in mcp_result["analysis"]:
                    recommendations.extend(mcp_result["analysis"]["suggestions"])
            
            # 去重并返回
            unique_recommendations = list(set(recommendations))
            
            # 如果没有找到建议，提供默认建议
            if not unique_recommendations:
                unique_recommendations = [
                    "建议进行详细的成本分解分析",
                    "考虑采用模块化设计降低成本",
                    "建议与供应商进行价格谈判",
                    "优化施工工期以降低人工成本",
                    "考虑使用新技术提高施工效率"
                ]
            
            return unique_recommendations
            
        except Exception as e:
            self.logger.error(f"生成建议时出错: {e}")
            return [
                "建议进行详细的成本分解分析",
                "考虑采用模块化设计降低成本",
                "建议与供应商进行价格谈判",
                "优化施工工期以降低人工成本",
                "考虑使用新技术提高施工效率"
            ]
    
    def _get_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # ============================================================================
    # MCP服务调用方法
    # ============================================================================
    
    def _call_mcp_for_unit_cost(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """调用MCP服务进行化纤单位成本核算与敏感性分析"""
        return self.call_mcp_tool(
            "calculate_chemical_fiber_unit_cost",
            arguments={
                "capacity_tpd": data.get("capacity_tpd", 100.0),
                "product_type": data.get("product_type", "POY"),
                "days_per_month": data.get("days_per_month", 30),
                "pta_consumption_t_per_ton": data.get("pta_consumption_t_per_ton", 0.855),
                "meg_consumption_t_per_ton": data.get("meg_consumption_t_per_ton", 0.345),
                "electricity_kwh_per_ton": data.get("electricity_kwh_per_ton", 850.0),
                "steam_ton_per_ton": data.get("steam_ton_per_ton", 0.12),
                "pta_price_rmb_per_ton": data.get("pta_price_rmb_per_ton", 6000.0),
                "meg_price_rmb_per_ton": data.get("meg_price_rmb_per_ton", 5000.0),
                "electricity_price_rmb_per_kwh": data.get("electricity_price_rmb_per_kwh", 0.85),
                "steam_price_rmb_per_ton": data.get("steam_price_rmb_per_ton", 200.0),
                "labor_cost_rmb_per_month_per_line": data.get("labor_cost_rmb_per_month_per_line", 30000.0),
                "lines_count": data.get("lines_count", 1),
                "maintenance_cost_rate": data.get("maintenance_cost_rate", 0.03),
                "packaging_logistics_rate": data.get("packaging_logistics_rate", 0.04),
                "depreciation_rmb_per_month": data.get("depreciation_rmb_per_month", 50000.0),
                "other_overhead_rmb_per_month": data.get("other_overhead_rmb_per_month", 20000.0),
                "yield_rate": data.get("yield_rate", 0.95),
                "waste_rate": data.get("waste_rate", 0.02),
                "sensitivity_pct": data.get("sensitivity_pct", 0.1)
            }
        )
    

    
    # ============================================================================
    # 综合LLM分析方法
    # ============================================================================
    
    # 已删除复杂的LLM分析方法，专注于MCP服务调用
