interface Greeting {
  message: string;
}

function formatGreeting(name: string): string {
  return `Hello, ${name}`;
}

class Greeter {
  private name: string;

  constructor(name: string) {
    this.name = name;
  }

  greet(punctuation: string = "!"): string {
    return `${formatGreeting(this.name)}${punctuation}`;
  }
}
