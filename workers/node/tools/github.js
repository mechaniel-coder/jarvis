/**
 * GitHub Integration Tool
 * Create issues, list repos, merge PRs, manage GitHub interactions
 */

const { Octokit } = require('@octokit/rest');

let octokit = null;

/**
 * Initialize GitHub client
 */
function initializeClient() {
  if (octokit) return octokit;
  
  const token = process.env.GITHUB_TOKEN;
  if (!token) {
    throw new Error('GITHUB_TOKEN environment variable not set');
  }
  
  octokit = new Octokit({ auth: token });
  console.log('[GitHub] Client initialized');
  
  return octokit;
}

/**
 * Create GitHub issue
 * @param {Object} args - { owner, repo, title, body, labels }
 */
async function create_issue(args) {
  const { owner, repo, title, body = '', labels = [] } = args;
  
  if (!owner || !repo || !title) {
    throw new Error('owner, repo, and title are required');
  }
  
  const client = initializeClient();
  
  try {
    const response = await client.issues.create({
      owner,
      repo,
      title,
      body,
      labels
    });
    
    return {
      success: true,
      issue_number: response.data.number,
      issue_url: response.data.html_url,
      created_at: response.data.created_at,
      state: response.data.state
    };
    
  } catch (error) {
    throw new Error(`Failed to create GitHub issue: ${error.message}`);
  }
}

/**
 * List repositories for authenticated user
 * @param {Object} args - { type, sort, direction }
 */
async function list_repos(args) {
  const { type = 'owner', sort = 'updated', direction = 'desc' } = args;
  
  const client = initializeClient();
  
  try {
    const response = await client.repos.listForAuthenticatedUser({
      type,
      sort,
      direction,
      per_page: 100
    });
    
    return {
      success: true,
      count: response.data.length,
      repos: response.data.map(repo => ({
        name: repo.name,
        url: repo.html_url,
        description: repo.description,
        language: repo.language,
        stars: repo.stargazers_count,
        watchers: repo.watchers_count,
        forks: repo.forks_count,
        open_issues: repo.open_issues_count
      }))
    };
    
  } catch (error) {
    throw new Error(`Failed to list GitHub repos: ${error.message}`);
  }
}

/**
 * Merge pull request
 * @param {Object} args - { owner, repo, pull_number, merge_method, commit_message }
 */
async function merge_pr(args) {
  const { owner, repo, pull_number, merge_method = 'merge', commit_message = '' } = args;
  
  if (!owner || !repo || !pull_number) {
    throw new Error('owner, repo, and pull_number are required');
  }
  
  const client = initializeClient();
  
  try {
    // Get PR details first
    const pr = await client.pulls.get({
      owner,
      repo,
      pull_number
    });
    
    if (pr.data.merged) {
      return {
        success: false,
        message: 'Pull request is already merged'
      };
    }
    
    // Merge PR
    const response = await client.pulls.merge({
      owner,
      repo,
      pull_number,
      merge_method,
      commit_message: commit_message || pr.data.title
    });
    
    return {
      success: true,
      merged: response.data.merged,
      sha: response.data.sha,
      message: response.data.message
    };
    
  } catch (error) {
    throw new Error(`Failed to merge GitHub PR: ${error.message}`);
  }
}

/**
 * Get pull request details
 * @param {Object} args - { owner, repo, pull_number }
 */
async function get_pr(args) {
  const { owner, repo, pull_number } = args;
  
  if (!owner || !repo || !pull_number) {
    throw new Error('owner, repo, and pull_number are required');
  }
  
  const client = initializeClient();
  
  try {
    const response = await client.pulls.get({
      owner,
      repo,
      pull_number
    });
    
    return {
      success: true,
      title: response.data.title,
      state: response.data.state,
      merged: response.data.merged,
      url: response.data.html_url,
      author: response.data.user.login,
      created_at: response.data.created_at,
      updated_at: response.data.updated_at,
      description: response.data.body
    };
    
  } catch (error) {
    throw new Error(`Failed to get GitHub PR: ${error.message}`);
  }
}

/**
 * Create comment on issue or PR
 * @param {Object} args - { owner, repo, issue_number, body }
 */
async function add_comment(args) {
  const { owner, repo, issue_number, body } = args;
  
  if (!owner || !repo || !issue_number || !body) {
    throw new Error('owner, repo, issue_number, and body are required');
  }
  
  const client = initializeClient();
  
  try {
    const response = await client.issues.createComment({
      owner,
      repo,
      issue_number,
      body
    });
    
    return {
      success: true,
      comment_id: response.data.id,
      comment_url: response.data.html_url,
      created_at: response.data.created_at,
      author: response.data.user.login
    };
    
  } catch (error) {
    throw new Error(`Failed to add GitHub comment: ${error.message}`);
  }
}

module.exports = {
  create_issue,
  list_repos,
  merge_pr,
  get_pr,
  add_comment
};
