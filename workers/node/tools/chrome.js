/**
 * Chrome Browser Automation Tool
 * Open URLs, interact with web pages, fill forms, take screenshots
 */

const puppeteer = require('puppeteer');
const path = require('path');

let browser = null;

/**
 * Initialize Chrome browser if not already done
 */
async function initializeBrowser() {
  if (browser) return browser;
  
  try {
    browser = await puppeteer.launch({
      headless: process.env.CHROME_HEADLESS !== 'false',
      args: [
        '--no-sandbox',
        '--disable-setuid-sandbox',
        '--disable-dev-shm-usage'
      ]
    });
    console.log('[Chrome] Browser initialized');
    return browser;
  } catch (error) {
    throw new Error(`Failed to launch Chrome: ${error.message}`);
  }
}

/**
 * Open URL in Chrome
 * @param {Object} args - { url, wait_time, wait_selector }
 */
async function open_url(args) {
  const { url, wait_time = 3000, wait_selector = null } = args;
  
  if (!url) {
    throw new Error('url is required');
  }
  
  const browser = await initializeBrowser();
  
  try {
    const page = await browser.newPage();
    await page.setDefaultTimeout(30000);
    
    await page.goto(url, { waitUntil: 'networkidle2' });
    
    if (wait_selector) {
      await page.waitForSelector(wait_selector, { timeout: wait_time });
    } else if (wait_time) {
      await page.waitForTimeout(wait_time);
    }
    
    const title = await page.title();
    const url_final = page.url();
    
    // Store page for potential future interactions
    global.currentPage = page;
    
    return {
      success: true,
      title,
      url: url_final,
      message: `Successfully opened ${url}`
    };
    
  } catch (error) {
    throw new Error(`Failed to open URL: ${error.message}`);
  }
}

/**
 * Click element on page
 * @param {Object} args - { selector }
 */
async function click_element(args) {
  const { selector } = args;
  
  if (!selector) {
    throw new Error('selector is required');
  }
  
  const page = global.currentPage;
  if (!page) {
    throw new Error('No page currently open. Use open_url first.');
  }
  
  try {
    await page.click(selector);
    await page.waitForTimeout(500);
    
    return {
      success: true,
      message: `Clicked element: ${selector}`
    };
    
  } catch (error) {
    throw new Error(`Failed to click element: ${error.message}`);
  }
}

/**
 * Fill form field
 * @param {Object} args - { selector, text }
 */
async function fill_form(args) {
  const { selector, text } = args;
  
  if (!selector || !text) {
    throw new Error('selector and text are required');
  }
  
  const page = global.currentPage;
  if (!page) {
    throw new Error('No page currently open. Use open_url first.');
  }
  
  try {
    await page.click(selector);
    await page.keyboard.type(text);
    
    return {
      success: true,
      message: `Filled form field: ${selector}`
    };
    
  } catch (error) {
    throw new Error(`Failed to fill form: ${error.message}`);
  }
}

/**
 * Take screenshot of current page
 * @param {Object} args - { filename }
 */
async function screenshot(args) {
  const { filename = 'screenshot.png' } = args;
  
  const page = global.currentPage;
  if (!page) {
    throw new Error('No page currently open. Use open_url first.');
  }
  
  try {
    const screenshotPath = path.join('/tmp', filename);
    await page.screenshot({ path: screenshotPath, fullPage: true });
    
    return {
      success: true,
      path: screenshotPath,
      filename,
      message: `Screenshot saved to ${screenshotPath}`
    };
    
  } catch (error) {
    throw new Error(`Failed to take screenshot: ${error.message}`);
  }
}

/**
 * Get page content/text
 * @param {Object} args - { selector }
 */
async function get_content(args) {
  const { selector = null } = args;
  
  const page = global.currentPage;
  if (!page) {
    throw new Error('No page currently open. Use open_url first.');
  }
  
  try {
    let content;
    if (selector) {
      content = await page.$eval(selector, el => el.textContent);
    } else {
      content = await page.content();
    }
    
    return {
      success: true,
      content,
      length: content.length
    };
    
  } catch (error) {
    throw new Error(`Failed to get content: ${error.message}`);
  }
}

/**
 * Close browser
 */
async function close_browser(args) {
  if (browser) {
    await browser.close();
    browser = null;
    global.currentPage = null;
  }
  
  return {
    success: true,
    message: 'Browser closed'
  };
}

module.exports = {
  open_url,
  click_element,
  fill_form,
  screenshot,
  get_content,
  close_browser
};
