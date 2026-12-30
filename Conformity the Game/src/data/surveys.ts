export type SurveyAnswer = {
  name: string
  aliases: string[]
  points: number
  percent: number
}

export type SurveyBoard = {
  crowd: string
  prompt: string
  answers: SurveyAnswer[]
  sourceName: string
  sourceUrl: string
  methodology: string
  statisticLabel: string
}

export type SurveyCategory = {
  name: string
  description: string
  boards: SurveyBoard[]
}

const answers = (
  rows: Array<[string, string[], number, number]>
): SurveyAnswer[] =>
  rows.map(([name, aliases, points, percent]) => ({
    name,
    aliases,
    points,
    percent,
  }))

export const surveyCategories: SurveyCategory[] = [
  {
    name: 'Food',
    description: 'Public survey results about pizza and breakfast',
    boards: [
      {
        crowd: '1,000 U.S. adult citizens',
        prompt: 'Name Americans’ favorite pizza topping.',
        sourceName: 'YouGov',
        sourceUrl: 'https://yougov.com/en-us/articles/45715-americans-favorite-pizza-topping-pepperoni-poll',
        methodology: 'YouGov, Mar. 11–14, 2023. 1,000 U.S. adults. Weighted to the U.S. population.',
        statisticLabel: 'share choosing as favorite',
        answers: answers([
          ['Pepperoni', ['pepperoni'], 24, 24],
          ['Sausage', ['sausage', 'italian sausage'], 13, 13],
          ['Extra Cheese', ['extra cheese', 'cheese'], 11, 11],
          ['Mushrooms', ['mushroom', 'mushrooms'], 9, 9],
          ['Chicken', ['chicken'], 6, 6],
          ['Pineapple', ['pineapple'], 2, 2],
        ]),
      },
      {
        crowd: '1,000 U.S. adult citizens',
        prompt: 'Name Americans’ preferred pizza crust style.',
        sourceName: 'YouGov',
        sourceUrl: 'https://yougov.com/en-us/articles/45715-americans-favorite-pizza-topping-pepperoni-poll',
        methodology: 'YouGov, Mar. 11–14, 2023. 1,000 U.S. adults. Weighted to the U.S. population.',
        statisticLabel: 'share of adults',
        answers: answers([
          ['Thin Crust', ['thin crust', 'thin'], 39, 39],
          ['Thick Crust', ['thick crust', 'thick'], 30, 30],
          ['Stuffed Crust', ['stuffed crust', 'stuffed'], 16, 16],
          ['No Preference', ['no preference', 'any crust'], 14, 14],
        ]),
      },
      {
        crowd: '1,295 U.S. adult citizens',
        prompt: 'Name Americans’ most popular way to eat eggs.',
        sourceName: 'YouGov',
        sourceUrl: 'https://yougov.com/en-us/articles/25615-how-americans-eggs-coffee-toast-bacon-breakfast',
        methodology: 'YouGov, 2019. 1,295 U.S. adults. Figures are weighted and representative of U.S. adults.',
        statisticLabel: 'share choosing this style',
        answers: answers([
          ['Scrambled', ['scrambled', 'scrambled eggs'], 36, 36],
          ['Over Easy', ['over easy', 'fried eggs'], 18, 18],
          ['Sunny Side Up', ['sunny side up', 'sunny side'], 12, 12],
          ['Over Medium', ['over medium'], 11, 11],
          ['Hard-Boiled', ['hard boiled', 'hardboiled'], 6, 6],
        ]),
      },
      {
        crowd: '1,373 YouGov panelists',
        prompt: 'Name a popular Thanksgiving dish.',
        sourceName: 'YouGov',
        sourceUrl: 'https://yougov.com/en-us/articles/33159-most-popular-thanksgiving-dish-poll',
        methodology: 'YouGov, 2020. 1,373 panelists randomly assigned to 7 head-to-head matchups.',
        statisticLabel: 'head-to-head win rate',
        answers: answers([
          ['Turkey', ['turkey', 'roast turkey'], 83, 83],
          ['Mashed Potatoes', ['mashed potatoes', 'mashed potato'], 78, 78],
          ['Stuffing', ['stuffing', 'dressing'], 77, 77],
          ['Bread or Rolls', ['bread', 'rolls', 'bread and rolls'], 74, 74],
          ['Ham', ['ham'], 67, 67],
          ['Mac and Cheese', ['mac and cheese', 'macaroni and cheese'], 62, 62],
        ]),
      },
    ],
  },
  {
    name: 'Holidays',
    description: 'Public survey results for seasonal favorites',
    boards: [
      {
        crowd: '1,000 U.S. adult citizens',
        prompt: 'Name Americans’ favorite holiday beverage.',
        sourceName: 'YouGov',
        sourceUrl: 'https://yougov.com/en-us/articles/44840-hot-chocolate-americans-favorite-holiday-beverage',
        methodology: 'YouGov, Dec. 12–16, 2022. 1,000 U.S. adults. Margin of error approximately 4%.',
        statisticLabel: 'share choosing as favorite',
        answers: answers([
          ['Hot Chocolate', ['hot chocolate', 'hot cocoa', 'cocoa'], 28, 28],
          ['Eggnog', ['eggnog'], 12, 12],
          ['Wine', ['wine'], 9, 9],
          ['Tea', ['tea'], 9, 9],
          ['Apple Cider', ['apple cider', 'cider'], 7, 7],
        ]),
      },
    ],
  },
  {
    name: 'Technology',
    description: 'Pew Research adoption survey',
    boards: [
      {
        crowd: '5,511 U.S. adult citizens',
        prompt: 'Name a social platform used by U.S. adults.',
        sourceName: 'Pew Research Center',
        sourceUrl: 'https://www.pewresearch.org/internet/fact-sheet/social-media/',
        methodology: 'Pew NPORS, Jan. 30–June 18, 2026. 5,511 U.S. adults. Margin of error plus or minus 1.8 points.',
        statisticLabel: 'share saying they ever use it',
        answers: answers([
          ['YouTube', ['youtube'], 84, 84],
          ['Facebook', ['facebook'], 70, 70],
          ['Instagram', ['instagram', 'insta'], 51, 51],
          ['TikTok', ['tiktok'], 37, 37],
          ['WhatsApp', ['whatsapp'], 33, 33],
          ['Reddit', ['reddit'], 25, 25],
        ]),
      },
    ],
  },
]
