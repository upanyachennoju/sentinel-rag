---
title: "GitLab Advanced Security - Hands-On Lab: Custom Security Rulesets"
description: "This Hands-On Guide demonstrates how to configure SAST and Secret Detection rulesets"
---

> Estimated time to complete: 15 minutes

## Task A. Setup the Project Structure

GitLab provides the ability to create custom rulesets to enhance the SAST and Secret Detection capabilities. This lab will guide you through the process of creating a custom ruleset and applying it to a project.

To start, let's create a new project in the lab environment:

1. Select **Create a project**.

1. Select **Create blank project**.

1. For the project name, type **Advanced Security Demo**.

1. Leave all other options as default and select **Create project**.

1. In the project, create a new file by selecting **+ > New file**.

1. Name the file `reporting.js`, and copy the following code into the file:

```js
app.post('/query', async (req, res) => {
  try {
    const { table, fields, where } = req.body;

    const result = await pool.query("SELECT " + fields + " FROM " + table + " WHERE " + where)

    res.json({
      success: true,
      data: result.rows,
      rowCount: result.rowCount,
      query: "SELECT " + fields + " FROM " + table + " WHERE " + where
    });

  } catch (error) {
    console.error('Database query error:', error.message);
    
    res.status(400).json({
      success: false,
      error: error.message
    });
  }
});
```

1. Commit the changes.

1. Create a new file by selecting **+ > New file**, and name it `.gitlab-ci.yml`.

1. We will implement the standard SAST scanner by copying in the following code:

```yaml
stages:
    - test

include:
  - component: gitlab.com/components/sast/sast@~latest

```

1. Commit the changes, and ensure that the pipeline runs successfully.

## Task B. Adding Custom Rules

Custom configurations are created in the `.gitlab/sast-ruleset.toml` file of your project.

1. Navigate back to the code repository.

1. Select **+ > New Directory**.

1. Name the directory `.gitlab`, select **Commit to the current main branch**, then select **Commit changes**.

1. Navigate into the .gitlab directory.

1. Inside the .gitlab directory, create a new file and name it `sast-ruleset.toml`. Within the `sast-ruleset.toml` file, we are going to create a new semgrep.passthrough, which will reference a .yml file containing our custom rule.

1. In the `sast-ruleset.toml` file, enter the following code:

```toml
[semgrep]
  description = "Rule for capturing default use of the pool.query method"

  [[semgrep.passthrough]]
    type = "file"
    value = "pool-query.yml"
```

1. Select **Commit changes**.

Now, we need to create the `pool-query.yml` file with our new custom rule. According to the passthrough, we have defined this file to be located in the root level of our directory.

1. Navigate back to the code repository.

1. Select **+ > New file** to create a new file.

1. Name the file `pool-query.yml`.

1. In this file, add the following content:

```yml
rules:
- id: improper-sql-field-validation
  pattern: |
    const $X = await pool.query(...)
  message: |
    Incorrect usage of pool.query, please use sendQueryValidateFields instead to ensure secure SQL queries
  severity: ERROR
  languages:
  - js
```

## Task C. Handling the Vulnerability

1. Wait for your SAST pipeline to complete after implementing the new rule change.

1. Once the pipeline has completed, select **Secure > Vulnerability report**.

1. You should see a Critical level vulnerability titled `Semgrep Finding: improper-sql-field-validation`. This is using the identifier we provided in the rule definition. Click on the vulnerability. You will see that the description matches the description we have provided in our rules as well.

1. Let's fix the vulnerability. Navigate back to the code repository.

1. Select the `reporting.js` file.

1. Select **Edit > Edit single file**.

1. Replace the line 

`const result = await pool.query("SELECT " + fields + " FROM " + table + " WHERE " + where)`

with the line

`const result = await sendQueryValidateFields(fields, table, where)`

Your code should now look like this:

```js
app.post('/query', async (req, res) => {
  try {
    const { table, fields, where } = req.body;

    const result = await sendQueryValidateFields(fields, table, where)

    res.json({
      success: true,
      data: result.rows,
      rowCount: result.rowCount
    });

  } catch (error) {
    console.error('Database query error:', error.message);
    
    res.status(400).json({
      success: false,
      error: error.message
    });
  }
});
```

1. Select **Commit changes**.

1. Ensure the main branch is selected and select **Commit changes**.

1. Once the pipeline is completed, navigate to **Secure > Vulnerability report**. You should see now that there are no vulnerabilities in your project.

## Lab Guide Complete

You have completed this lab exercise. You can view the other [lab guides for this course](/handbook/customer-experience/professional-services-engineering/education-services/ilt-labs/gitlabadvsechandson).

## Suggestions?

If you wish to make a change to the lab, please submit your changes via Merge Request.
