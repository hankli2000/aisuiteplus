# Credits and Attribution

This project combines and adapts code from two excellent open-source projects:

## aisuite

**Repository**: https://github.com/andrewyng/aisuite
**License**: MIT License
**Copyright**: (c) 2024 Andrew Ng

aisuite provides a unified API for working with multiple Generative AI providers. This project uses:
- Provider abstraction framework (`aisuiteplus/client.py`, `aisuiteplus/provider.py`)
- Framework components (`aisuiteplus/framework/`)
- Provider implementations (`aisuiteplus/providers/`)
- Utility functions (`aisuiteplus/utils/tools.py`)

**Original License**:
```
MIT License

Copyright (c) 2024 Andrew Ng

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and
associated documentation files (the "Software"), to deal in the Software without restriction, including
without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the
following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial
portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT
LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE
SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```

## ACE (Agentic Context Engineering)

**Repository**: https://github.com/ace-agent/ace
**License**: Apache License 2.0
**Copyright**: (c) 2025 ACE authors
**Paper**: [Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models](https://arxiv.org/abs/2510.04618)

ACE provides a framework for self-improving language models through playbook evolution. This project uses:
- Core agent implementations (`aisuiteplus/core/generator.py`, `reflector.py`, `curator.py`)
- Playbook management utilities (`aisuiteplus/playbook_utils.py`)
- Prompt templates (`aisuiteplus/prompts/`)
- Logging utilities (`aisuiteplus/logger.py`)
- Utility functions (`aisuiteplus/utils.py`)

**Original License**: Apache License 2.0 (see LICENSE-ACE.txt)

**Citation**:
```bibtex
@misc{zhang2025agenticcontextengineeringevolving,
      title={Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models},
      author={Qizheng Zhang and Changran Hu and Shubhangi Upasani and Boyuan Ma and Fenglu Hong and Vamsidhar Kamanuru and Jay Rainton and Chen Wu and Mengmeng Ji and Hanchen Li and Urmish Thakker and James Zou and Kunle Olukotun},
      year={2025},
      eprint={2510.04618},
      archivePrefix={arXiv},
      primaryClass={cs.LG},
      url={https://arxiv.org/abs/2510.04618},
}
```

## Modifications

This project adapts both codebases to:
- Use aisuite's Client for provider abstraction in ACE agents
- Simplify ACE workflow for online query-response (removed batch training modes)
- Combine both frameworks into a unified package

## Acknowledgments

Special thanks to:
- **Andrew Ng** and the aisuite contributors for the excellent provider abstraction framework
- **ACE authors** for the innovative playbook-based learning approach
- All contributors to both original projects
