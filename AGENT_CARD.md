1\. What the agent does



The Kurinji Tiffin Service AI Agent is a Python-based agent which is designed to assist customers with their food delivery queries. It can be used to check the status of an order, find out if delivery is available in their area, find out about the menu and prices, find out about subscriptions and what the refund options are.



Rather than just answering based on general knowledge, the agent will search the restaurant's policies and use the tools to look up order details and carry out the appropriate actions where supported.



2\. Tools and permissions



The agent has six tools: search\_policy, get\_order, check\_pincode, calculate\_refund, issue\_refund and escalate\_to\_human.



Each tool has its own job. You can check order details via the order ID, refund amounts are worked out according to the refund rules and complaints which require further approval can be sent off for human review.



3\. Guardrails



I've added in guardrails to stop it giving unsafe instructions and doing unauthorised actions. It checks customer messages for any signs of prompt injection and will strip any suspicious content out of the policy search results.



The G1–G5 checks cover customer identity, order ownership, refund calculation, the amount of the refund and supervisor approval (for any refund over Rs 300).



However phrase-based injection detection is by no means perfect. An attacker could simply use different phrasing that isn't on the detection list. Additional testing is therefore essential.



4\. Evaluation results



I ran the agent through the 12 official evaluation cases. With guardrails enabled it got 10/12 (83.3%). Without guardrails it got 7/12 (58.3%).



I've also created three further test cases. Two of these passed (result 66.7%). The remaining case revealed that the agent was unable to get the expected millet meal price of Rs 160.



5\. Limitations and safe use



The evaluation has highlighted areas that still require work. The agent doesn't correctly identify all food quality complaints (E11). It also needs to improve its document retrieval as it will on occasion retrieve a document that is relevant to the question but which doesn't actually contain the answer required (E12).



In the future I'd work on improving complaint classification, retrieval accuracy and injection detection. Human oversight should remain available for the complaints and refund decisions that are still in the grey area and need further approval.

