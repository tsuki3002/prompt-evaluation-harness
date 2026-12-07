# Research Paper Reflection

**Paper reviewed:** “Which Agent Causes Task Failures and When? On Automated Failure Attribution of LLM Multi-Agent Systems” by Shaokun Zhang et al. (ICML 2025).

### Overview of the paper

This research focuses on a major challenge in LLM-based multi-agent systems: understanding exactly where and why a task goes wrong. When several agents work together, an incorrect final response does not necessarily mean the last agent caused the problem. The error could have originated much earlier in the workflow.

To investigate this, the authors developed the Who&When dataset, containing failure traces from 127 multi-agent systems. They explored different approaches to locating the responsible agent and the step at which the failure occurred, including analysing the entire trace, narrowing down the trace using binary search, and checking each step sequentially. Their findings highlight how challenging accurate failure diagnosis remains. Even the best-performing approach achieved 53.5% accuracy in identifying the responsible agent and only 14.2% in pinpointing the exact failure step.

### How this can be applied to our Helpora project

A useful takeaway for our Helpora evaluation pipeline is that debugging should focus on the sequence of operations rather than only the final generated answer. We should maintain records of what happens at every important stage, including document retrieval, prompt preparation, tool calls, LLM responses, and evaluation.

For instance, during our outdated-document experiment, the issue originated when the system retrieved an older pricing policy instead of the current one. The incorrect information at that stage could then influence all subsequent processing. By examining the trace from beginning to end, we can identify the earliest incorrect step and address the actual cause. This is more effective than immediately modifying the prompt or assuming that the language model is responsible for every failure.

### Limitations and my perspective

One aspect I find important is that automated failure detection should not be considered completely dependable on its own. The relatively low accuracy reported for identifying the exact failure step shows that these methods can struggle when traces contain many interconnected operations. Identifying a potentially responsible component is useful, but it does not always establish that the component caused the failure.

In our project, I would therefore treat automated diagnosis as an initial investigation tool. The suggested failure point should be checked against the recorded inputs, outputs, tool responses, and execution order before implementing a correction. Human review is particularly important when a wrong diagnosis could lead to changes in prompts, retrieval logic, or business rules.

### Final thoughts

This paper helped me understand that debugging an AI system involves more than finding an incorrect response. It requires understanding how information moves through the system and determining where the original mistake was introduced. For our Helpora project, maintaining detailed traces and investigating failures step by step can make the evaluation process more reliable and help us improve the correct component instead of applying unnecessary changes.

### Reference

Zhang, S., Yin, M., Zhang, J., Liu, J., Han, Z., Zhang, J., Li, B., Wang, C., Wang, H., Chen, Y., & Wu, Q. (2025). *Which Agent Causes Task Failures and When? On Automated Failure Attribution of LLM Multi-Agent Systems*. Proceedings of the 42nd International Conference on Machine Learning, PMLR 267, 76583–76599.